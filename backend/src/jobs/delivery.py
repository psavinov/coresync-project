"""Delivery router job (I-11.07): every minute, send email (and later push) for inbox notifications according to
the user's preferences, quiet hours and presence, and retry failed deliveries."""
import logging

from jobs import _db, job

log = logging.getLogger("jobs.delivery")


@job(queue="email", max_retries=1, time_limit_seconds=55)
def route_notifications():
    from notifications.router import run
    counts = run(_db())
    if any(counts.values()):
        log.info("delivery router: %s", counts)
    return counts
