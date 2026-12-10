"""Queue a templated email (plans/11 I-11.x, used by I-05.05+).

With Redis configured, the email is sent by the worker (`send_templated_email` job:
retries with backoff, never slows the request). Without Redis (plain
`python main.py`, tests) it's sent inline, so local development still works.
Failures are logged, never raised to the caller: an email problem must not
break sign-up or a password change.
"""
import logging

from dramatiq.brokers.stub import StubBroker

import metrics

from jobs import enqueue, job
from jobs import runtime

log = logging.getLogger(__name__)


def _send_now(template, to, lang, params, category, headers=None):
    from db.connection import get_db
    from email_delivery import bounces
    from email_delivery.sender import get_email_sender
    from util.users import normalize_email
    # I-11.10: nothing goes to an address that hard-bounced; mail to known users carries a VERP return path.
    user = get_db().users.find_one({"email": normalize_email(to)},
                                   {"email_status": 1, "email_preferences": 1, "subscribed_to_news": 1,
                                    "email_complained_at": 1})
    if bounces.is_undeliverable(user):
        log.info("Not sending %s email: address is undeliverable", template)
        metrics.count("email_total", category=category, outcome="suppressed_undeliverable")      # OB-06
        return None
    from email_delivery import unsubscribe
    if user and not unsubscribe.wants(user, category):     # I-11.09/I-11.11: opted out or complained
        log.info("Not sending %s email: the user opted out of %s mail", template, category)
        metrics.count("email_total", category=category, outcome="suppressed_preference")
        return None
    return_path = bounces.verp_address(user["_id"]) if user else None
    try:
        sent = get_email_sender().send(template, to, lang, params, category=category, return_path=return_path,
                                       headers=headers)
    except Exception:
        metrics.count("email_total", category=category, outcome="failed")      # the job still retries
        raise
    metrics.count("email_total", category=category, outcome="sent")
    return sent


@job(queue="email", max_retries=8)
def send_templated_email(template, to, lang, params, category="transactional", headers=None):
    _send_now(template, to, lang, params, category, headers)


def send_email_later(template, to, lang="en", params=None, category="transactional", headers=None):
    """`headers`: extra message headers, e.g. {"Reply-To": …} (I-14.11)."""
    params = params or {}
    try:
        if isinstance(runtime.broker, StubBroker):
            _send_now(template, to, lang, params, category, headers)
        else:
            extra = {"headers": headers} if headers else {}     # unchanged job message for plain emails
            enqueue(send_templated_email, template, to, lang, params, category, **extra)
    except Exception:
        log.exception("Could not send %s email", template)
