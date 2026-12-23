"""Reminder skips ("hide for today"; "stop reminding" is a pause since I-04.30, util/pauses.py), formerly the `notifications` collection (I-08.01).

The collection was renamed to free `notifications` for the real inbox (plans/08). Migration 0015 renames it; until
one day after that deploy, reads and deletes also look at the old name so a skip written by a not-yet-updated
replica keeps working. Set READ_LEGACY to False (and drop the legacy name) in the follow-up release.
"""
COLLECTION = "reminder_skips"
LEGACY_COLLECTION = "notifications"
READ_LEGACY = False  # I-08.01 compatibility window closed: the inbox (I-08.02) now owns `notifications`


def _collections(db):
    return [db[COLLECTION], db[LEGACY_COLLECTION]] if READ_LEGACY else [db[COLLECTION]]


def collection(db):
    return db[COLLECTION]


def skipped_action_ids(db, user_id, now):
    """Actions whose skip hasn't expired yet."""
    query = {"user_id": user_id, "expire_at": {"$gte": now}}
    return {doc["action_id"] for coll in _collections(db) for doc in coll.find(query, {"action_id": 1})}


def delete_many(db, query):
    return sum(coll.delete_many(query).deleted_count for coll in _collections(db))
