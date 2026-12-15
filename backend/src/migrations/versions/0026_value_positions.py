"""Value order (I-04.10): back-fill `values.position` per user in the order the app showed so far (most important
first, then title), and index (user_id, position)."""
from db.indexes import create_indexes, drop_index

SPEC = [("values", [("user_id", 1), ("position", 1)], {"name": "user_position"})]


def up(db):
    create_indexes(db, SPEC)
    for user_id in db.values.distinct("user_id", {"position": None}):
        ordered = db.values.find({"user_id": user_id}, {"_id": 1}).sort([("weight", -1), ("title", 1)])
        for position, value in enumerate(ordered):
            db.values.update_one({"_id": value["_id"]}, {"$set": {"position": position}})


def down(db):
    drop_index(db.values, "user_position")
    db.values.update_many({}, {"$unset": {"position": ""}})
