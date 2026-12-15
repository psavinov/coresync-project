"""In-app inbox (I-08.02): indexes on `notifications` (freed by 0015). Any leftover skip documents (written by an
old replica during the 0015 window) are moved to `reminder_skips` first so they can't collide with the inbox."""
from db.indexes import INBOX_INDEXES, create_indexes, drop_index


def up(db):
    leftovers = list(db.notifications.find({"action_id": {"$exists": True}, "expire_at": {"$exists": True}}))
    for doc in leftovers:
        db.reminder_skips.update_one({"user_id": doc["user_id"], "action_id": doc["action_id"]},
                                     {"$setOnInsert": doc}, upsert=True)
    if leftovers:
        db.notifications.delete_many({"_id": {"$in": [d["_id"] for d in leftovers]}})
    for name, info in db.notifications.index_information().items():   # old skip indexes, if the rename never ran
        if name != "_id_" and name not in {o["name"] for _, _, o in INBOX_INDEXES}:
            drop_index(db.notifications, name)
    create_indexes(db, INBOX_INDEXES)


def down(db):
    for collection, _, options in INBOX_INDEXES:
        drop_index(db[collection], options["name"])
