"""Bounce mailbox reader (I-11.10): every 5 minutes, parse new DSNs from the bounce mailbox over IMAP.

Configure BOUNCE_IMAP_HOST / _PORT / _USER / _PASSWORD / _SSL (GreenMail locally: `docker compose --profile mail`).
Without BOUNCE_IMAP_HOST the job does nothing.
"""
import imaplib
import logging
import ssl as ssl_lib
import time

from flask import current_app

import metrics

from jobs import _db, job

IMAP_TIMEOUT_SECONDS = 30

log = logging.getLogger(__name__)


def connect(config, prefix="bounce_imap"):
    """A logged-in IMAP connection from `<prefix>_host/_port/_user/_password/_ssl`, or None without a host."""
    host = config.get(f"{prefix}_host")
    if not host:
        return None
    ssl = config.get(f"{prefix}_ssl")
    port = int(config.get(f"{prefix}_port") or (993 if ssl else 143))
    # SF-022: imaplib's default SSL context checks neither the certificate nor the host name; verify both.
    # BR-02: a mailbox server that stops answering must not hold the job until its time limit.
    imap = (imaplib.IMAP4_SSL(host, port, ssl_context=ssl_lib.create_default_context(), timeout=IMAP_TIMEOUT_SECONDS)
            if ssl else imaplib.IMAP4(host, port, timeout=IMAP_TIMEOUT_SECONDS))
    imap.login(config.get(f"{prefix}_user") or "", config.get(f"{prefix}_password") or "")
    return imap


@job(queue="email", max_retries=3, time_limit_seconds=120)
def read_bounce_mailbox():
    from email_delivery.bounces import read_mailbox
    try:
        imap = connect(current_app.config)
        if imap is None:
            return []
        try:
            outcomes = read_mailbox(_db(), imap)
        finally:
            imap.logout()
    except Exception:
        metrics.count("inbound_mail_poll_failures_total", mailbox="bounce")      # OB-06
        raise
    metrics.set_gauge("inbound_mail_last_poll_timestamp_seconds", time.time(), mailbox="bounce")
    log.info("bounce mailbox: %s", {o: outcomes.count(o) for o in set(outcomes)})
    return outcomes
