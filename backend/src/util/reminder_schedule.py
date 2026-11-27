"""Next reminder fire time per action (I-08.11, plans/08 §8.3.2).

`reminder_schedule` holds one row per action with `notify` on: `{_id: action_id, action_id, user_id, next_fire_at
(naive UTC), local_time "HH:MM", tz}`. The worker loop (I-08.12) picks rows with `next_fire_at <= now`; this module
keeps them right on action create / update / delete / archive / restore and on a user's timezone change.

Fire time = the action's local `start_date` time of day on its next occurrence (report.occurrences), converted with
the user's stored timezone via zoneinfo. A time that doesn't exist on a spring-forward day (02:30 in a gap) fires at
the equivalent instant (03:30 local); on a fall-back day the first of the repeated times is used.
"""
import datetime as dt

from flask import current_app, has_app_context

from report.occurrences import occurrences
from util.archive import ACTIVE
from util.time_util import UTC, parse_timezone, utcnow

COLLECTION = "reminder_schedule"
HORIZON_DAYS = 400   # a yearly action recurs within 366 days; one-offs are looked up directly


def user_timezone(user):
    """The stored profile timezone (no request header: the worker has no request), then the app default, then UTC."""
    default = current_app.config.get("default_timezone") if has_app_context() else None
    return parse_timezone((user or {}).get("timezone")) or parse_timezone(default) or parse_timezone("UTC")


def _to_utc(local, tz):
    return local.replace(tzinfo=tz, fold=0).astimezone(UTC).replace(tzinfo=None)


def next_fire_at(action, tz, now=None):
    """Naive UTC datetime of the next reminder strictly after `now` (naive UTC), or None."""
    start = action.get("start_date")
    if not isinstance(start, dt.datetime):
        return None
    now = now or utcnow()
    local_today = now.replace(tzinfo=UTC).astimezone(tz).date()
    for day in occurrences(action, local_today, local_today + dt.timedelta(days=HORIZON_DAYS)):
        fire = _to_utc(dt.datetime.combine(day, start.time()), tz)
        if fire > now:
            return fire
    return None


def sync_action(db, action, tz, now=None):
    """Upsert or remove the action's row. Returns the next fire time (or None when it won't remind)."""
    fire = None
    if action.get("notify") and not action.get("archived_at"):
        fire = next_fire_at(action, tz, now)
    if fire is None:
        db[COLLECTION].delete_one({"_id": action["_id"]})
        return None
    db[COLLECTION].update_one({"_id": action["_id"]}, {"$set": {
        "action_id": action["_id"], "user_id": action["user_id"], "next_fire_at": fire,
        "local_time": action["start_date"].strftime("%H:%M"), "tz": tz.key}}, upsert=True)
    return fire


def remove_actions(db, action_ids):
    db[COLLECTION].delete_many({"_id": {"$in": list(action_ids)}})


def resync_user(db, user_id, tz, now=None):
    """Rebuild every row of a user (timezone change, value/goal archive or restore). Returns rows kept."""
    db[COLLECTION].delete_many({"user_id": user_id})
    kept = 0
    for action in db.actions.find({"user_id": user_id, "notify": True, **ACTIVE}):
        kept += sync_action(db, action, tz, now) is not None
    return kept


# --- worker loop (I-08.12) ----------------------------------------------------------------------------------------

LEASE = dt.timedelta(seconds=120)
BATCH = 500
LATE_AFTER = dt.timedelta(hours=6)   # a reminder this late (worker was down) is dropped, not sent the next day


def lease_due(db, worker_id, now=None):
    """Atomically take one due row (next_fire_at <= now) that no live worker holds, or None."""
    now = now or utcnow()
    from pymongo import ReturnDocument
    return db[COLLECTION].find_one_and_update(
        {"next_fire_at": {"$lte": now}, "$or": [{"lease_until": None}, {"lease_until": {"$lt": now}}]},
        {"$set": {"lease_until": now + LEASE, "leased_by": worker_id}},
        sort=[("next_fire_at", 1)], return_document=ReturnDocument.AFTER)


def _skipped(db, action, day, now):
    from util import reminder_skips
    if action["_id"] in reminder_skips.skipped_action_ids(db, action["user_id"], now):
        return True
    return db.action_logs.find_one({"action_id": action["_id"], "occurrence_date": day.isoformat()}) is not None


def _summarized(db, user_id):
    from notifications.morning import summary_time
    return bool(summary_time(db, user_id))


def fire(db, row, worker_id, now=None):
    """Send the reminder for a leased row (unless skipped or already checked in) and move it to the next fire.
    Returns "sent", "duplicate", "skipped", "summarized", "late" or "removed"."""
    from notifications.service import notify
    now = now or utcnow()
    action = db.actions.find_one({"_id": row["_id"], **ACTIVE})
    if not action or not action.get("notify"):
        db[COLLECTION].delete_one({"_id": row["_id"], "leased_by": worker_id})
        return "removed"
    tz = parse_timezone(row.get("tz")) or parse_timezone("UTC")
    day = row["next_fire_at"].replace(tzinfo=UTC).astimezone(tz).date()
    outcome = "skipped"
    if now - row["next_fire_at"] > LATE_AFTER:
        outcome = "late"
    elif _summarized(db, action["user_id"]):
        outcome = "summarized"            # I-08.21: the morning summary replaces per-action reminders
    elif not _skipped(db, action, day, now):
        doc = notify(action["user_id"], "reminder.due", "REMINDER_DUE", {"summary": action.get("summary", "")},
                     data={"action_id": action["_id"], "goal_id": action.get("goal_id"),
                           "value_id": action.get("value_id"), "date": day.isoformat()},
                     priority="high", dedupe_key=f"reminder:{action['_id']}:{day.isoformat()}", db=db)
        outcome = "sent" if doc else "duplicate"
    upcoming = next_fire_at(action, tz, max(now, row["next_fire_at"]))
    if upcoming is None:
        db[COLLECTION].delete_one({"_id": row["_id"], "leased_by": worker_id})
    else:   # only the lease holder moves the row on (a worker whose lease expired changes nothing)
        db[COLLECTION].update_one({"_id": row["_id"], "leased_by": worker_id},
                                  {"$set": {"next_fire_at": upcoming, "lease_until": None, "leased_by": None}})
    return outcome


def run_due(db, worker_id, now=None, limit=BATCH):
    """Process up to `limit` due rows. Returns {outcome: count}."""
    counts = {}
    for _ in range(limit):
        row = lease_due(db, worker_id, now)
        if row is None:
            break
        outcome = fire(db, row, worker_id, now)
        counts[outcome] = counts.get(outcome, 0) + 1
    return counts
