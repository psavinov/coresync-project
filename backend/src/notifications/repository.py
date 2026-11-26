"""Inbox storage (I-08.02): insert once per (user, dedupe_key), page newest first, mark read.

Indexes (db/indexes.py INBOX_INDEXES): (user_id, _id desc) for paging, unique partial (user_id, dedupe_key),
TTL 90 days on created_at.
"""
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from notifications.model import InboxNotification
from util.time_util import utcnow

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
    query = {"user_id": user_id}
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


def mark_delivered(db, notification_id, channel, now=None):
    db[COLLECTION].update_one({"_id": notification_id}, {"$set": {f"delivered.{channel}_at": now or utcnow()}})
