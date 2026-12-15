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
    names = db.list_collection_names()
    if OLD in names and NEW in names and db[OLD].count_documents({}) == 0:
        db[OLD].drop()                     # an empty inbox left by 0021's down(): nothing to lose
        names.remove(OLD)
    if OLD in names and NEW in names:
        # BI-012: since 0021 `notifications` is the inbox; renaming back would collide with it (nothing is changed).
        raise RuntimeError("Can't revert 0015: `notifications` is the inbox's collection since 0021. "
                           "Restore the backup taken before the deploy instead (docs/runbooks/deploy-rollback.md).")
    if NEW in names:
        db[NEW].rename(OLD)
