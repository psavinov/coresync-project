"""Support mailbox reader (I-11.13): every 5 minutes, file new mail to support@ as support tickets.

Configure SUPPORT_IMAP_HOST / _PORT / _USER / _PASSWORD / _SSL (GreenMail locally: `docker compose --profile mail`,
user `support`). Without SUPPORT_IMAP_HOST the job does nothing. The filing rules are in `support/inbound.py`.
"""
import logging

from flask import current_app

from jobs import _db, job
from jobs.bounces import connect

log = logging.getLogger("jobs.support_mailbox")


@job(queue="email", max_retries=3, time_limit_seconds=120)
def read_support_mailbox():
    from support.inbound import read_mailbox
    imap = connect(current_app.config, "support_imap")
    if imap is None:
        return []
    try:
        outcomes = read_mailbox(_db(), imap)
    finally:
        imap.logout()
    log.info("support mailbox: %s", {o: outcomes.count(o) for o in set(outcomes)})
    return outcomes
