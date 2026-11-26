"""Weekly report snapshots (I-02.21): a dispatcher every 5 minutes (plus a daily schedule sync) and the per-user
job. See report/weekly.py."""
import datetime
import logging

from jobs import _db, job

log = logging.getLogger("jobs.weekly_reports")


@job(queue="default", max_retries=3, time_limit_seconds=120)
def create_weekly_report(user_id, run_at):
    from report.weekly import create_weekly
    result = create_weekly(_db(), user_id, datetime.datetime.fromisoformat(run_at))
    return result if isinstance(result, str) else result["_id"]


@job(queue="default", max_retries=1, time_limit_seconds=240)
def dispatch_weekly_reports():
    from jobs.schedules import dispatch_due
    from report.weekly import KIND, next_run
    return dispatch_due(_db(), KIND, create_weekly_report, lambda row, now: next_run(row.get("tz") or "UTC", now))


@job(queue="default", max_retries=1, time_limit_seconds=600)
def sync_weekly_report_schedules():
    from report.weekly import ensure_schedules
    added = ensure_schedules(_db())
    log.info("weekly report schedules added: %s", added)
    return added
