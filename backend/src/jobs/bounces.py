"""Bounce mailbox reader (I-11.10): every 5 minutes, parse new DSNs from the bounce mailbox over IMAP.

Configure BOUNCE_IMAP_HOST / _PORT / _USER / _PASSWORD / _SSL (GreenMail locally: `docker compose --profile mail`).
Without BOUNCE_IMAP_HOST the job does nothing.
"""
import imaplib
import logging

from flask import current_app

from jobs import _db, job

log = logging.getLogger("jobs.bounces")


def connect(config):
    host = config.get("bounce_imap_host")
    if not host:
        return None
    port = int(config.get("bounce_imap_port") or (993 if config.get("bounce_imap_ssl") else 143))
    imap = imaplib.IMAP4_SSL(host, port) if config.get("bounce_imap_ssl") else imaplib.IMAP4(host, port)
    imap.login(config.get("bounce_imap_user") or "", config.get("bounce_imap_password") or "")
    return imap


@job(queue="email", max_retries=3, time_limit_seconds=120)
def read_bounce_mailbox():
    from email_delivery.bounces import read_mailbox
    imap = connect(current_app.config)
    if imap is None:
        return []
    try:
        outcomes = read_mailbox(_db(), imap)
    finally:
        imap.logout()
    log.info("bounce mailbox: %s", {o: outcomes.count(o) for o in set(outcomes)})
    return outcomes
