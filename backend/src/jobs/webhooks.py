"""Webhook delivery jobs (I-15.13): one attempt per message; the retry schedule lives in webhooks/service.py."""
from jobs import _db, job
from webhooks import service


@job(queue="webhooks", max_retries=0, time_limit_seconds=60)
def deliver_webhook(delivery_id):
    service.deliver(_db(), delivery_id)


@job(queue="webhooks", max_retries=0, time_limit_seconds=240)
def sweep_webhook_deliveries():
    """Every minute: due attempts the worker didn't get (no Redis when emitted, a restart, a lost message)."""
    db = _db()
    for delivery_id in service.due(db):
        service.deliver(db, delivery_id)
