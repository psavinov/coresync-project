"""Support mailbox reader (I-11.13): every 5 minutes, file new mail to support@ as support tickets.

Configure SUPPORT_IMAP_HOST / _PORT / _USER / _PASSWORD / _SSL (GreenMail locally: `docker compose --profile mail`,
user `support`). Without SUPPORT_IMAP_HOST the job does nothing. The filing rules are in `support/inbound.py`.
"""
import logging
import time

from flask import current_app

import metrics

from jobs import _db, job
from jobs.bounces import connect

log = logging.getLogger(__name__)


@job(queue="email", max_retries=3, time_limit_seconds=120)
def read_support_mailbox():
    from support.inbound import read_mailbox
    try:
        imap = connect(current_app.config, "support_imap")
        if imap is None:
            return []
        try:
            outcomes = read_mailbox(_db(), imap)
        finally:
            imap.logout()
    except Exception:
        metrics.count("inbound_mail_poll_failures_total", mailbox="support")      # OB-06
        raise
    metrics.set_gauge("inbound_mail_last_poll_timestamp_seconds", time.time(), mailbox="support")
    log.info("support mailbox: %s", {o: outcomes.count(o) for o in set(outcomes)})
    return outcomes
