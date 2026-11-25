"""Queue a templated email (plans/11 I-11.x, used by I-05.05+).

With Redis configured, the email is sent by the worker (`send_templated_email` job:
retries with backoff, never slows the request). Without Redis (plain
`python main.py`, tests) it's sent inline, so local development still works.
Failures are logged, never raised to the caller: an email problem must not
break sign-up or a password change.
"""
import logging

from dramatiq.brokers.stub import StubBroker

from jobs import enqueue, job
from jobs import runtime

log = logging.getLogger(__name__)


def _send_now(template, to, lang, params, category):
    from email_delivery.sender import get_email_sender
    get_email_sender().send(template, to, lang, params, category=category)


@job(queue="email", max_retries=8)
def send_templated_email(template, to, lang, params, category="transactional"):
    _send_now(template, to, lang, params, category)


def send_email_later(template, to, lang="en", params=None, category="transactional"):
    params = params or {}
    try:
        if isinstance(runtime.broker, StubBroker):
            _send_now(template, to, lang, params, category)
        else:
            enqueue(send_templated_email, template, to, lang, params, category)
    except Exception:
        log.exception("Could not send %s email", template)
