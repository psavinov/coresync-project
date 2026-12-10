"""Bounce handling (I-11.10, plans/11 §11.2): VERP return paths and a DSN parser.

Every email to a known user goes out with the envelope sender `bounce+<user_id>.<sig>@<BOUNCE_DOMAIN>` (VERP), so
a bounce report (DSN, RFC 3464) arriving in the bounce mailbox says which user it's about even when the remote
server rewrites the recipient. A hard bounce (Action: failed, Status 5.x.x) marks the user's address
`undeliverable`: sending stops (outbox) and the app asks them to fix it (I-11.12). Soft bounces (4.x.x, delayed)
are counted; SOFT_BOUNCE_LIMIT in a row also mark it undeliverable. Changing the email clears the status.

Only reports carrying a valid VERP signature change anything (B-020): the bounce mailbox takes mail from anyone,
so a hand-written DSN naming a victim's address in `Final-Recipient` must not stop their email. Genuine reports
for our mail always carry the signature; unsigned ones are logged and counted as "unsigned".
"""
import email
import email.policy
import hashlib
import hmac
import logging
import re

from flask import current_app

import metrics

from util.time_util import utcnow

log = logging.getLogger(__name__)

UNDELIVERABLE = "undeliverable"
SOFT_BOUNCE_LIMIT = 5
SIG_LENGTH = 10
VERP_RE = re.compile(r"bounce\+([A-Za-z0-9_-]+)\.([0-9a-f]{%d})@" % SIG_LENGTH, re.IGNORECASE)


def _sig(user_id, secret=None):
    key = (secret or current_app.config["secret_key"]).encode()
    return hmac.new(key, f"verp:{user_id}".encode(), hashlib.sha256).hexdigest()[:SIG_LENGTH]


def bounce_domain():
    configured = current_app.config.get("bounce_domain")
    if configured:
        return configured
    sender = current_app.config.get("email_from") or "no-reply@coresync.me"
    return sender.rsplit("@", 1)[-1].strip("> ")


def verp_address(user_id):
    """Envelope sender for mail to this user (local part ≤ 64 chars for ULID / ObjectId ids)."""
    return f"bounce+{user_id}.{_sig(user_id)}@{bounce_domain()}"


def user_from_verp(address):
    match = VERP_RE.search(address or "")
    secrets = [current_app.config["secret_key"], current_app.config.get("secret_key_previous")]
    if not match or not any(s and hmac.compare_digest(match.group(2).lower(), _sig(match.group(1), s)) for s in secrets):
        return None   # bounces of mail sent before a key rotation still match (I-13.18)
    return match.group(1)


def _addr(value):
    """'rfc822; a@b.c' → 'a@b.c'."""
    value = str(value or "").strip()
    return value.split(";", 1)[-1].strip().strip("<>").lower() if value else None


def parse_dsn(raw):
    """Bounce report bytes → list of {user_id, recipient, action, status, diagnostic, hard}. [] if not a DSN."""
    msg = email.message_from_bytes(raw if isinstance(raw, bytes) else raw.encode(), policy=email.policy.default)
    user_id = None
    for header in ("X-Original-To", "Delivered-To", "To"):
        user_id = user_from_verp(str(msg.get(header, "")))
        if user_id:
            break
    results = []
    for part in msg.walk():
        if part.get_content_type() != "message/delivery-status":
            continue
        blocks = part.get_payload()
        for block in (blocks[1:] if isinstance(blocks, list) else []):     # block 0: per-message fields
            action = str(block.get("Action", "")).strip().lower()
            status = str(block.get("Status", "")).strip()
            if not action:
                continue
            results.append({
                "user_id": user_id,
                "recipient": _addr(block.get("Final-Recipient") or block.get("Original-Recipient")),
                "action": action, "status": status,
                "diagnostic": str(block.get("Diagnostic-Code", "")).strip()[:300] or None,
                "hard": action == "failed" and status.startswith("5"),
            })
    return results


def apply_bounce(db, bounce, now=None):
    """Update the user the bounce is about. Returns "hard", "soft", "ignored", "unsigned" or "unknown_user"."""
    outcome = _apply_bounce(db, bounce, now)
    if outcome in ("hard", "soft"):
        metrics.count("email_bounces_total", kind=outcome)      # OB-06
    return outcome


def _apply_bounce(db, bounce, now=None):
    now = now or utcnow()
    if not bounce.get("user_id"):   # B-020: never trust the recipient address alone
        log.info("ignoring bounce without a valid VERP signature (action=%s status=%s)",
                 bounce.get("action"), bounce.get("status"))
        return "unsigned"
    user = db.users.find_one({"_id": bounce["user_id"]}, {"email": 1, "soft_bounces": 1})
    if user is None:
        return "unknown_user"
    if bounce["action"] not in ("failed", "delayed"):
        return "ignored"
    detail = {"status": bounce["status"], "diagnostic": bounce["diagnostic"], "at": now}
    if bounce["hard"] or (user.get("soft_bounces") or 0) + 1 >= SOFT_BOUNCE_LIMIT:
        db.users.update_one({"_id": user["_id"]}, {"$set": {"email_status": UNDELIVERABLE, "email_status_at": now,
                                                            "last_bounce": detail}})
        return "hard" if bounce["hard"] else "soft"
    db.users.update_one({"_id": user["_id"]}, {"$inc": {"soft_bounces": 1}, "$set": {"last_bounce": detail}})
    return "soft"


def is_undeliverable(user):
    return (user or {}).get("email_status") == UNDELIVERABLE


def process_message(db, raw):
    """A DSN (bounce) or, failing that, an ARF spam complaint (I-11.11)."""
    bounces = parse_dsn(raw)
    if bounces:
        return [apply_bounce(db, b) for b in bounces]
    from email_delivery.complaints import process_message as process_complaint
    return process_complaint(db, raw)


def read_mailbox(db, imap):
    """Process every unseen message of an open imaplib-style connection; processed ones are deleted."""
    imap.select("INBOX")
    _, data = imap.search(None, "UNSEEN")
    outcomes = []
    for num in (data[0].split() if data and data[0] else []):
        _, parts = imap.fetch(num, "(RFC822)")
        raw = next((p[1] for p in parts if isinstance(p, tuple)), b"")
        try:
            outcomes.extend(process_message(db, raw))
        except Exception:                     # a malformed report must not block the rest
            log.exception("could not parse bounce message %s", num)
            continue
        imap.store(num, "+FLAGS", "\\Deleted")
    imap.expunge()
    return outcomes
