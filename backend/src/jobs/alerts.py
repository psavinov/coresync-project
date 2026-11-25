"""Alert emails sent by the worker (plans/11 I-12.12)."""
from jobs import job


@job(queue="email", max_retries=3)
def send_error_alert(to, fp, source, error_type, message, route, request_id):
    from util.error_tracking import send_alert
    send_alert(to, fp, source, error_type, message, route, request_id)
