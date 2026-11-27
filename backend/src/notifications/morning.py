"""Morning summary (I-08.21, plans/08 §8.3.2): one "today you have N actions" notification at the user's preferred
time (`notification_preferences.morning_summary`, "HH:MM" local) instead of one reminder per action.

Uses the per-user `schedules` pattern (jobs/schedules.py, kind `morning_summary`): setting the preference adds or
moves the user's row, clearing it removes the row; a daily sync repairs drift. `send(user_id, run_at)` counts the
actions due that local day that aren't checked in yet; the dedupe key `morning:<user>:<local date>` makes it exactly
one summary per day however often the job runs. While the summary is on, the per-action reminder job skips its
notifications (util/reminder_schedule.fire).
"""
import datetime as dt

from jobs.schedules import next_daily_run, remove_schedule, upsert_schedule
from util.archive import ACTIVE
from util.reminder_schedule import user_timezone
from util.time_util import UTC, utcnow

KIND = "morning_summary"
PREFERENCES = "notification_preferences"
TEXT = {   # the reminder email's "{summary}" line, in the user's language
    "en": ("You have {count} action today", "You have {count} actions today"),
    "ru": ("Сегодня у вас {count} действие", "Сегодня у вас действий: {count}"),
    "es": ("Hoy tienes {count} acción", "Hoy tienes {count} acciones"),
}


def summary_time(db, user_id):
    """The user's "HH:MM", or None when the morning summary is off."""
    return (db[PREFERENCES].find_one({"_id": user_id}, {"morning_summary": 1}) or {}).get("morning_summary")


def next_run(db, user_id, tz, after):
    at = summary_time(db, user_id)
    if not at:
        return None
    hour, minute = (int(part) for part in at.split(":"))
    return next_daily_run(after, tz, hour, minute)


def sync_user(db, user_id, now=None):
    """Add, move or remove the user's schedule row after a preference change."""
    user = db.users.find_one({"_id": user_id}, {"timezone": 1}) or {}
    tz = user_timezone(user).key
    upcoming = next_run(db, user_id, tz, now or utcnow())
    if upcoming is None:
        remove_schedule(db, KIND, user_id)
    else:
        upsert_schedule(db, KIND, user_id, upcoming, tz)


def ensure_schedules(db, now=None):
    """Daily repair: a row for everyone with a summary time, none for the rest. Returns the number of rows synced."""
    wanted = {p["_id"] for p in db[PREFERENCES].find({"morning_summary": {"$nin": [None, ""]}}, {"_id": 1})}
    scheduled = {row["user_id"] for row in db.schedules.find({"kind": KIND}, {"user_id": 1})}
    for user_id in wanted ^ scheduled:
        sync_user(db, user_id, now)
    return len(wanted ^ scheduled)


def due_count(db, user_id, day):
    from report.occurrences import occurrences
    actions = db.actions.find({"user_id": user_id, **ACTIVE},
                              {"repeat": 1, "repeat_rule": 1, "start_date": 1, "end_date": 1})
    due = {a["_id"] for a in actions if occurrences(a, day, day)}
    if not due:
        return 0
    logged = {log["action_id"] for log in db.action_logs.find(
        {"user_id": user_id, "occurrence_date": day.isoformat(), "action_id": {"$in": list(due)}}, {"action_id": 1})}
    return len(due - logged)


def send(db, user_id, run_at, now=None):
    """The summary for the local day of `run_at` (naive UTC). Returns the notification, or a reason."""
    from notifications.service import notify
    if not summary_time(db, user_id):
        return "off"
    user = db.users.find_one({"_id": user_id}, {"timezone": 1, "language": 1})
    if user is None:
        return "no_user"
    day = run_at.replace(tzinfo=UTC).astimezone(user_timezone(user)).date()
    if now and (now - run_at) > dt.timedelta(hours=6):
        return "late"            # the worker was down: don't send a morning summary in the evening
    count = due_count(db, user_id, day)
    if not count:
        return "nothing_due"
    one, many = TEXT.get(user.get("language"), TEXT["en"])
    doc = notify(user_id, "reminder.due", "MORNING_SUMMARY",
                 {"count": count, "summary": (one if count == 1 else many).format(count=count)},
                 data={"date": day.isoformat(), "link": "/app"}, dedupe_key=f"morning:{user_id}:{day.isoformat()}",
                 db=db)
    return doc or "duplicate"
