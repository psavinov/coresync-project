"""Spam complaints (I-11.11, plans/11 §11.2): ARF feedback reports (RFC 5965) from mailbox providers' feedback
loops. A complaint unsubscribes the user from every non-transactional category (`users.email_complained_at`,
every `email_preferences.<category> = false`, marketing consent withdrawn); account and security mail still goes.

The user is found from the original message: our VERP return path (Original-Mail-From or the attached
Return-Path). Reports without a valid VERP signature are ignored ("unsigned", B-020): anyone can mail the
bounce mailbox, and the recipient address alone would let them unsubscribe any user. Point the FBL / abuse@ address at the bounce mailbox: the
bounce job (jobs/bounces.py) processes both kinds of report.
"""
import email
import email.policy
import logging

import metrics
from email_delivery.bounces import user_from_verp
from email_delivery.unsubscribe import UNSUBSCRIBABLE
from util.time_util import utcnow

log = logging.getLogger(__name__)


def _addr(value):
    value = str(value or "").strip().strip("<>")
    return value.split(";", 1)[-1].strip().strip("<>").lower() or None


def parse_arf(raw):
    """Feedback report bytes → [{user_id, recipient, feedback_type}]; [] when it isn't an ARF report."""
    msg = email.message_from_bytes(raw if isinstance(raw, bytes) else raw.encode(), policy=email.policy.default)
    if msg.get_content_type() != "multipart/report" or msg.get_param("report-type") != "feedback-report":
        return []
    fields, original = None, None
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype == "message/feedback-report":
            payload = part.get_payload()
            fields = payload[0] if isinstance(payload, list) and payload else email.message_from_string(
                part.get_content() if hasattr(part, "get_content") else str(payload))
        elif ctype in ("message/rfc822", "text/rfc822-headers"):
            payload = part.get_payload()
            original = payload[0] if isinstance(payload, list) and payload else email.message_from_string(str(payload))
    if fields is None:
        return []
    user_id = user_from_verp(str(fields.get("Original-Mail-From", "")))
    if not user_id and original is not None:
        user_id = user_from_verp(str(original.get("Return-Path", "")))
    recipient = _addr(fields.get("Original-Rcpt-To")) or (_addr(original.get("To")) if original is not None else None)
    return [{"user_id": user_id, "recipient": recipient,
             "feedback_type": str(fields.get("Feedback-Type", "abuse")).strip().lower()}]


def apply_complaint(db, complaint, now=None):
    """Returns "complained", "ignored" (not an abuse report), "unsigned" (no valid VERP) or "unknown_user"."""
    outcome = _apply_complaint(db, complaint, now)
    if outcome == "complained":
        metrics.count("email_bounces_total", kind="complaint")      # OB-06
    return outcome


def _apply_complaint(db, complaint, now=None):
    if complaint["feedback_type"] not in ("abuse", "fraud", "virus", "other"):
        return "ignored"
    if not complaint.get("user_id"):   # B-020: never trust the recipient address alone
        log.info("ignoring complaint without a valid VERP signature (feedback_type=%s)", complaint["feedback_type"])
        return "unsigned"
    user = db.users.find_one({"_id": complaint["user_id"]}, {"_id": 1})
    if user is None:
        return "unknown_user"
    now = now or utcnow()
    sets = {"email_complained_at": now, "subscribed_to_news": False,
            **{f"email_preferences.{category}": False for category in UNSUBSCRIBABLE}}
    db.users.update_one({"_id": user["_id"]}, {"$set": sets})
    from auth.consents import record_consent
    record_consent(user["_id"], "marketing", False, source="complaint", db=db, at=now)
    return "complained"


def process_message(db, raw):
    return [apply_complaint(db, c) for c in parse_arf(raw)]
