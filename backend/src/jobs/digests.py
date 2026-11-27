"""Digest emails (I-11.08): dispatchers for 08:00 daily / Sunday 18:00 weekly local, a daily schedule sync, and the
per-user job. See notifications/digests.py."""
import datetime

from jobs import _db, job


@job(queue="email", max_retries=3, time_limit_seconds=120)
def send_digest_email(user_id, run_at, frequency="daily"):
    from notifications.digests import send_digest
    return send_digest(_db(), user_id, frequency, datetime.datetime.fromisoformat(run_at))


@job(queue="email", max_retries=1, time_limit_seconds=240)
def send_daily_digest_email(user_id, run_at):
    return send_digest_email.fn(user_id, run_at, "daily")


@job(queue="email", max_retries=1, time_limit_seconds=240)
def send_weekly_digest_email(user_id, run_at):
    return send_digest_email.fn(user_id, run_at, "weekly")


@job(queue="default", max_retries=1, time_limit_seconds=240)
def dispatch_digests():
    from jobs.schedules import dispatch_due
    from notifications.digests import KINDS, next_run
    db = _db()
    actors = {"daily": send_daily_digest_email, "weekly": send_weekly_digest_email}
    return {frequency: dispatch_due(db, kind, actors[frequency],
                                    lambda row, now, f=frequency: next_run(f, row.get("tz") or "UTC", now))
            for frequency, kind in KINDS.items()}


@job(queue="default", max_retries=1, time_limit_seconds=600)
def sync_digest_schedules():
    from notifications.digests import ensure_schedules
    ensure_schedules(_db())


# --- morning summary (I-08.21): same per-user schedule pattern ---------------------------------------------------

@job(queue="default", max_retries=3, time_limit_seconds=60)
def send_morning_summary(user_id, run_at):
    from notifications.morning import send
    from util.time_util import utcnow
    result = send(_db(), user_id, datetime.datetime.fromisoformat(run_at), now=utcnow())
    return result if isinstance(result, str) else result["_id"]


@job(queue="default", max_retries=1, time_limit_seconds=240)
def dispatch_morning_summaries():
    from jobs.schedules import dispatch_due, utcnow as now_utc
    from notifications.morning import KIND, next_run
    db = _db()
    return dispatch_due(db, KIND, send_morning_summary,
                        lambda row, now: next_run(db, row["user_id"], row.get("tz") or "UTC", now)
                        or now_utc() + datetime.timedelta(days=3650))


@job(queue="default", max_retries=1, time_limit_seconds=600)
def sync_morning_summary_schedules():
    from notifications.morning import ensure_schedules
    return ensure_schedules(_db())
