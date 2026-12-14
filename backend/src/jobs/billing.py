"""Billing jobs (plan 10): process a Stripe webhook event, retry the ones left behind, reconcile daily."""
import logging

from dramatiq.brokers.stub import StubBroker

from billing import service, stripe_api
from jobs import _db, enqueue, job, runtime

log = logging.getLogger(__name__)


@job(queue="billing", max_retries=8, time_limit_seconds=60)
def process_billing_event(event_id):
    service.process_event(_db(), event_id)


@job(queue="billing", max_retries=0, time_limit_seconds=240)
def sweep_billing_events():
    """Every 5 minutes: events whose job never finished (no Redis at the time, Stripe unreachable, a restart)."""
    db = _db()
    for event_id in service.pending_events(db):
        try:
            service.process_event(db, event_id)
        except Exception:
            log.exception("billing: event %s still failing", event_id)


@job(queue="billing", max_retries=2, time_limit_seconds=600)
def reconcile_billing():
    """E-10.10, daily: Stripe's subscriptions against role assignments; a no-op without Stripe configured."""
    from flask import current_app
    if not stripe_api.configured(current_app.config):
        return None
    return service.reconcile(_db())


def schedule_event(event_id):
    """Process now when there's no real broker (tests, a bare dev process), else in the worker."""
    if isinstance(runtime.broker, StubBroker):
        try:
            service.process_event(_db(), event_id)
        except Exception:
            log.exception("billing: event %s failed; the sweep retries it", event_id)
        return
    try:
        enqueue(process_billing_event, event_id)
    except Exception:          # the event is stored: the sweep picks it up within minutes
        log.exception("billing: could not enqueue event %s", event_id)
