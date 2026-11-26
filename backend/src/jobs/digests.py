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
