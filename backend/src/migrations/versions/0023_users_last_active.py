"""Retention (I-13.12): back-fill `users.last_active_at` from the newest session (or the sign-up date) and index it."""
from util.time_util import utcnow
from db.indexes import drop_index


def up(db):
    db.users.create_index([("last_active_at", 1)], name="last_active_at")
    now = utcnow()
    for user in db.users.find({"last_active_at": None}, {"create_date": 1}):
        session = db.sessions.find_one({"user_id": user["_id"]}, {"last_used_at": 1}, sort=[("last_used_at", -1)])
        last = (session or {}).get("last_used_at") or user.get("create_date") or now
        db.users.update_one({"_id": user["_id"]}, {"$set": {"last_active_at": last}})


def down(db):
    drop_index(db.users, "last_active_at")
