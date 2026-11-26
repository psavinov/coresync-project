"""`reminder_schedule` (I-08.11): indexes, plus a row for every active action that already has `notify` on."""
from db.indexes import REMINDER_SCHEDULE_INDEXES, create_indexes
from util.archive import ACTIVE
from util.reminder_schedule import COLLECTION, sync_action, user_timezone


def up(db):
    create_indexes(db, REMINDER_SCHEDULE_INDEXES)
    users = {}
    for action in db.actions.find({"notify": True, **ACTIVE}):
        uid = action["user_id"]
        if uid not in users:
            users[uid] = user_timezone(db.users.find_one({"_id": uid}, {"timezone": 1}))
        sync_action(db, action, users[uid])


def down(db):
    db[COLLECTION].drop()
