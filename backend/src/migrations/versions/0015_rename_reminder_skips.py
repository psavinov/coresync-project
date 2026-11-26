"""Rename `notifications` (reminder skips) to `reminder_skips` (I-08.01); frees the name for the inbox (plans/08).

Same documents, same TTL: a rename keeps the indexes. If both collections exist (a skip was written to the old
name by a replica still running the previous release), the old documents are merged in and the old one dropped.
"""
from db.indexes import REMINDER_SKIP_INDEXES, create_indexes

OLD, NEW = "notifications", "reminder_skips"


def up(db):
    names = db.list_collection_names()
    if OLD in names and NEW not in names:
        db[OLD].rename(NEW)
    elif OLD in names:
        for doc in db[OLD].find():
            db[NEW].update_one({"user_id": doc["user_id"], "action_id": doc["action_id"]},
                               {"$setOnInsert": doc}, upsert=True)
        db[OLD].drop()
    create_indexes(db, REMINDER_SKIP_INDEXES)


def down(db):
    if NEW in db.list_collection_names():
        db[NEW].rename(OLD)
