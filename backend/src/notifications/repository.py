"""Inbox storage (I-08.02): insert once per (user, dedupe_key), page newest first, mark read.

Indexes (db/indexes.py INBOX_INDEXES): (user_id, _id desc) for paging, unique partial (user_id, dedupe_key),
TTL 90 days on created_at. B-110: cleared notifications (`cleared_at`) are kept until the TTL but never listed.
"""
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from notifications.model import InboxNotification
from util.time_util import utcnow
from util.ulid import new_ulid

COLLECTION = "notifications"
PAGE_LIMIT, MAX_PAGE_LIMIT = 20, 100


def insert(db, notification: InboxNotification):
    """The stored document, or None when the dedupe key was already used for this user (a no-op)."""
    doc = notification.to_bson()
    try:
        db[COLLECTION].insert_one(doc)
    except DuplicateKeyError:
        return None
    return doc


def page(db, user_id, before=None, limit=PAGE_LIMIT, unread=False):
    query = {"user_id": user_id, "cleared_at": None}
    if before:
        query["_id"] = {"$lt": before}
    if unread:
        query["read_at"] = None
    limit = max(1, min(int(limit), MAX_PAGE_LIMIT))
    return list(db[COLLECTION].find(query).sort("_id", -1).limit(limit))


def unread_count(db, user_id):
    return db[COLLECTION].count_documents({"user_id": user_id, "read_at": None})


def mark_read(db, user_id, notification_id, now=None):
    """The updated doc (None if not the user's). Already-read notifications keep their first read time."""
    now = now or utcnow()
    doc = db[COLLECTION].find_one_and_update({"_id": notification_id, "user_id": user_id, "read_at": None},
                                             {"$set": {"read_at": now}}, return_document=ReturnDocument.AFTER)
    return doc or db[COLLECTION].find_one({"_id": notification_id, "user_id": user_id})


def mark_all_read(db, user_id, now=None):
    return db[COLLECTION].update_many({"user_id": user_id, "read_at": None},
                                      {"$set": {"read_at": now or utcnow()}}).modified_count


def clear(db, user_id, notification_id, now=None):
    """B-110: dismiss one notification (it also counts as read). The undo batch id, or None if not the user's."""
    now, batch = now or utcnow(), new_ulid()
    query = {"_id": notification_id, "user_id": user_id, "cleared_at": None}
    if db[COLLECTION].find_one(query, {"_id": 1}) is None:
        return None
    db[COLLECTION].update_one({**query, "read_at": None}, {"$set": {"read_at": now}})   # keeps a first read time
    db[COLLECTION].update_one(query, {"$set": {"cleared_at": now, "cleared_batch": batch}})
    return batch


def clear_read(db, user_id, now=None, include_unread=False):
    """B-110: clear every read notification (`include_unread`: every one, the unread ones are marked read first, as
    seen, so no digest sends them later). `(count, undo batch id)`."""
    now, batch = now or utcnow(), new_ulid()
    if include_unread:
        mark_all_read(db, user_id, now)
    count = db[COLLECTION].update_many({"user_id": user_id, "read_at": {"$ne": None}, "cleared_at": None},
                                       {"$set": {"cleared_at": now, "cleared_batch": batch}}).modified_count
    return count, batch


def restore(db, user_id, batch):
    """Undo one clear (B-110): the notifications of `batch` come back (read)."""
    return db[COLLECTION].update_many({"user_id": user_id, "cleared_batch": batch},
                                      {"$set": {"cleared_at": None}, "$unset": {"cleared_batch": ""}}).modified_count


def mark_delivered(db, notification_id, channel, now=None):
    db[COLLECTION].update_one({"_id": notification_id}, {"$set": {f"delivered.{channel}_at": now or utcnow()}})
