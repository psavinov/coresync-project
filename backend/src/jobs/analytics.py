"""Writes analytics events queued by `analytics.track()` (plans/11 I-14.02)."""
import datetime

from jobs import _db, job


@job(queue="analytics", max_retries=5, time_limit_seconds=30)
def record_analytics_event(event):
    from analytics.tracking import store_event
    event = dict(event, ts=datetime.datetime.fromisoformat(event["ts"]))
    store_event(_db(), event)
