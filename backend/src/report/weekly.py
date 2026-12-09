"""Weekly automatic snapshot (I-02.21, plans/02 §2.7): Sunday 18:00 in each user's timezone.

Uses the per-user `schedules` pattern (jobs/schedules.py, kind `weekly_report`): `ensure_schedules()` adds a row for
every user that wants weekly reports (`users.reports.auto_weekly`, default on), `dispatch_due()` enqueues
`create_weekly(user_id, run_at)` for due rows and moves them a week on (DST-safe via next_weekly_run).

A snapshot is only made for **active** users (a session used in the last ACTIVE_DAYS) and at most once per user per
local week (the week is identified by the Sunday's date), so a retried or duplicated job changes nothing. The
snapshot's `report.ready` notification comes from the producer in report/store.py. Opted-in users then get a
weekly AI recap (`jobs.ai.create_weekly_ai_summary`, I-16.09).
"""
import datetime as dt
import logging

from jobs.schedules import next_weekly_run, remove_schedule, upsert_schedule
from rbac.service import compute
from report import store
from util.reminder_schedule import user_timezone
from util.time_util import UTC, utcnow

log = logging.getLogger(__name__)

KIND = "weekly_report"
SUNDAY, HOUR = 6, 18
ACTIVE_DAYS = 30


def wants_weekly(user):
    return ((user or {}).get("reports") or {}).get("auto_weekly", True) is not False


def is_active(db, user_id, now):
    since = now - dt.timedelta(days=ACTIVE_DAYS)
    return db.sessions.find_one({"user_id": user_id, "last_used_at": {"$gte": since}}, {"_id": 1}) is not None


def next_run(tz_name, after):
    return next_weekly_run(after, tz_name, SUNDAY, HOUR)


def ensure_schedules(db, now=None):
    """Add missing rows for users who want weekly reports and drop rows of users who opted out. Returns added."""
    now = now or utcnow()
    scheduled = {row["user_id"] for row in db.schedules.find({"kind": KIND}, {"user_id": 1})}
    added = 0
    for user in db.users.find({}, {"timezone": 1, "reports": 1}):
        if not wants_weekly(user):
            if user["_id"] in scheduled:
                remove_schedule(db, KIND, user["_id"])
            continue
        if user["_id"] not in scheduled:
            tz = user_timezone(user).key
            upsert_schedule(db, KIND, user["_id"], next_run(tz, now), tz)
            added += 1
    return added


def create_weekly(db, user_id, run_at, now=None):
    """The snapshot for the week whose Sunday 18:00 is `run_at` (naive UTC). Returns the snapshot, or a reason."""
    now = now or utcnow()
    user = db.users.find_one({"_id": user_id})
    if user is None or not wants_weekly(user):
        return "opted_out"
    if not compute(db, user_id, now)[0].enabled("reports.auto_weekly"):
        return "not_in_plan"                            # I-07.14: the schedule stays, so an upgrade just works
    if not is_active(db, user_id, now):
        return "inactive"
    local_day = run_at.replace(tzinfo=UTC).astimezone(user_timezone(user)).date()
    week = local_day.isoformat()
    if db.reports.find_one({"user_id": user_id, "trigger": "weekly", "week": week}, {"_id": 1}):
        return "exists"
    doc = store.create_snapshot(db, user_id, local_day, "weekly", now=now, extra={"week": week})
    _queue_ai_summary(db, user, doc)
    return doc


def _queue_ai_summary(db, user, doc):
    """I-16.09: opted-in users get an AI recap of the week after the snapshot (the job checks plan, activity and
    the kill switch). A queue problem never breaks the snapshot."""
    from ai import weekly as ai_weekly
    if not ai_weekly.wanted(db, user):
        return
    try:
        from jobs import enqueue
        from jobs.ai import create_weekly_ai_summary
        enqueue(create_weekly_ai_summary, user["_id"], doc["_id"], idempotency_key=f"ai-weekly:{doc['_id']}")
    except Exception:
        log.exception("weekly AI summary not queued for %s", user["_id"])
