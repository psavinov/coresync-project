"""Pauses (I-04.30, 2026-12-23): a "stop reminding" (`reminder_skips` mode 2) hid the action from Today but still counted
it as missed. Every live one becomes a pause of its action from the day it was set (after the last check-in since), until
the user resumes; the skip goes. Idempotent."""
import datetime as dt

from util.pauses import DAY, is_open
from util.reminder_schedule import sync_action, user_timezone
from util.time_util import UTC, utcnow

STOPPED = 2


def up(db):
    now = utcnow()
    for skip in list(db.reminder_skips.find({"mode": STOPPED, "expire_at": {"$gte": now}})):
        action = db.actions.find_one({"_id": skip["action_id"]})
        if action:
            tz = user_timezone(db.users.find_one({"_id": action["user_id"]}, {"timezone": 1}))
            today = now.replace(tzinfo=UTC).astimezone(tz).date()
            since = (skip.get("last_modified_date") or now).replace(tzinfo=UTC).astimezone(tz).date()
            last = db.action_logs.find_one({"action_id": action["_id"], "occurrence_date": {"$gte": since.isoformat()}},
                                           sort=[("occurrence_date", -1)])
            if last:
                since = dt.date.fromisoformat(last["occurrence_date"]) + DAY
            pauses = action.get("pauses") or []
            if not any(is_open(p, today) for p in pauses):
                pauses = [*pauses, {"from": since.isoformat(), "source": "action"}]
                db.actions.update_one({"_id": action["_id"]}, {"$set": {"pauses": pauses}, "$inc": {"version": 1}})
                sync_action(db, {**action, "pauses": pauses}, tz, now)
        db.reminder_skips.delete_one({"_id": skip["_id"]})


def down(db):
    """A pause does everything the skip did; nothing to put back."""
