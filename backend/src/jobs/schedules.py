"""Per-user time-based scheduling (plans/11 I-12.09).

Jobs like "weekly report every Sunday 18:00 in the user's timezone" don't get one
cron entry per user. Instead each (kind, user) has one document in `schedules`:

    {kind, user_id, next_run_at (UTC, naive), tz, lease_until}

A periodic dispatcher (every minute) calls `dispatch_due(kind, actor, next_run)`:
it leases due rows (safe with several dispatchers), enqueues the job with an
idempotency key per user and run time, and moves `next_run_at` forward.
"""
import datetime
from zoneinfo import ZoneInfo

from pymongo import ReturnDocument

SCHEDULES = "schedules"
UTC = datetime.timezone.utc


def utcnow():
    return datetime.datetime.now(UTC).replace(tzinfo=None)


def _to_utc_naive(local_dt):
    return local_dt.astimezone(UTC).replace(tzinfo=None)


def next_daily_run(after_utc, tz, hour, minute=0):
    """Next UTC instant strictly after `after_utc` when the local clock in `tz` shows hour:minute.

    DST-safe: computed on local calendar days, so 18:00 stays 18:00 local across
    transitions. A time that doesn't exist (spring-forward gap) fires at the
    shifted instant; an ambiguous one (fall-back) fires once, at the first occurrence.
    """
    zone = ZoneInfo(tz)
    local_after = after_utc.replace(tzinfo=UTC).astimezone(zone)
    day = local_after.date()
    for _ in range(3):
        candidate = datetime.datetime(day.year, day.month, day.day, hour, minute, tzinfo=zone, fold=0)
        result = _to_utc_naive(candidate)
        if result > after_utc:
            return result
        day += datetime.timedelta(days=1)
    raise AssertionError("unreachable")  # pragma: no cover


def next_weekly_run(after_utc, tz, weekday, hour, minute=0):
    """Like next_daily_run, on a given ISO weekday (Monday=0 ... Sunday=6)."""
    probe = after_utc
    for _ in range(8):
        result = next_daily_run(probe, tz, hour, minute)
        if result.replace(tzinfo=UTC).astimezone(ZoneInfo(tz)).weekday() == weekday:
            return result
        probe = result
    raise AssertionError("unreachable")  # pragma: no cover


def upsert_schedule(db, kind, user_id, next_run_at, tz="UTC"):
    db[SCHEDULES].update_one(
        {"kind": kind, "user_id": user_id},
        {"$set": {"next_run_at": next_run_at, "tz": tz}, "$unset": {"lease_until": ""}},
        upsert=True)


def remove_schedule(db, kind, user_id=None):
    query = {"kind": kind} if user_id is None else {"kind": kind, "user_id": user_id}
    db[SCHEDULES].delete_many(query)


def claim_due(db, kind, now=None, lease_seconds=300):
    """Lease one due schedule row or return None."""
    now = now or utcnow()
    return db[SCHEDULES].find_one_and_update(
        {"kind": kind, "next_run_at": {"$lte": now},
         "$or": [{"lease_until": {"$exists": False}}, {"lease_until": {"$lt": now}}]},
        {"$set": {"lease_until": now + datetime.timedelta(seconds=lease_seconds)}},
        sort=[("next_run_at", 1)], return_document=ReturnDocument.AFTER)


def complete(db, row, next_run_at):
    db[SCHEDULES].update_one({"_id": row["_id"]},
                             {"$set": {"next_run_at": next_run_at}, "$unset": {"lease_until": ""}})


def dispatch_due(db, kind, actor, next_run, now=None, limit=1000):
    """Enqueue `actor(user_id, run_at_iso)` for every due row; `next_run(row, now)` gives the next time."""
    from jobs import enqueue
    now = now or utcnow()
    dispatched = 0
    while dispatched < limit:
        row = claim_due(db, kind, now)
        if row is None:
            break
        run_at = row["next_run_at"].isoformat()
        enqueue(actor, row["user_id"], run_at, idempotency_key=f"{kind}:{row['user_id']}:{run_at}")
        complete(db, row, next_run(row, now))
        dispatched += 1
    return dispatched
