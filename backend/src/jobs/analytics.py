"""Writes analytics events queued by `analytics.track()` (plans/11 I-14.02)."""
import datetime

from jobs import _db, job


@job(queue="analytics", max_retries=5, time_limit_seconds=30)
def record_analytics_event(event):
    from analytics.tracking import store_event
    event = dict(event, ts=datetime.datetime.fromisoformat(event["ts"]))
    store_event(_db(), event)


@job(queue="default", max_retries=1, time_limit_seconds=1800)
def aggregate_metrics_daily():
    """Nightly (I-14.06): recompute `metrics_daily` for the last BACKFILL_DAYS days."""
    from analytics.metrics import aggregate_recent
    return aggregate_recent(_db())


@job(queue="default", max_retries=1, time_limit_seconds=600)
def aggregate_metrics_today():
    """Hourly (I-14.06): today's partial `metrics_daily` row."""
    from analytics.metrics import aggregate_today
    return aggregate_today(_db())


@job(queue="default", max_retries=1, time_limit_seconds=900)
def aggregate_plan_stats():
    """Hourly (OB-12): plan structure and stock counts → one `plan_stats` document for the business exporter."""
    from analytics.plan_stats import aggregate
    return aggregate(_db())["duration_seconds"]
