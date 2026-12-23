"""Support tickets (I-14.11, plans/14 §14.4): one place for feedback, bug reports, feature requests and support mail.

Collection `support_tickets`:

    {_id (uuid), ref ("T7K2Q9": short, shown in email subjects), user_id (or None), email, name,
     type: "feedback" | "bug" | "feature" | "support", source: "widget" | "email" | "admin",
     subject, status: "open" | "pending" | "resolved" | "closed", assignee (staff user id or None),
     context: {app_version, route, locale, theme, request_id},     # no PII beyond the user id
     messages: [{_id, from: "user" | "staff", author (staff user id for replies), body, at, emailed,
                 message_id (the email's Message-ID: inbound mail, and our replies, for threading, I-11.13)}],
     attachments: [{_id, content_type, size, data (bytes), at}],   # widget screenshots (I-14.12), never listed
     created_at, updated_at, last_message_at}

Tickets are created by `create_ticket` (the in-app widget I-14.12, the inbound mailbox I-11.13); staff work them
through the admin API (`support/admin_controller.py`). A staff reply is emailed to the ticket's address
(`support_reply` template) with Reply-To set to SUPPORT_EMAIL. Tickets belong to the user: exported with their data
and erased with the account (`util/account_deletion.OWNED_BY_USER_ID`).
"""
import base64
import binascii
import re
import secrets

from flask import current_app

from db.model.base import new_id
from metrics import count
from util.images import InvalidImage, clean_image, webp_bytes
from util.time_util import utcnow
from util.users import normalize_email

COLLECTION = "support_tickets"
TYPES = ("feedback", "bug", "feature", "support")
SOURCES = ("widget", "email", "admin")
STATUSES = ("open", "pending", "resolved", "closed")
CONTEXT_KEYS = ("app_version", "route", "locale", "theme", "request_id")
MAX_SUBJECT = 200
MAX_BODY = 10_000
_REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # no 0/O, 1/I
MAX_SCREENSHOT = 2 * 1024 * 1024                         # decoded bytes
MAX_STORED_SCREENSHOT = 4 * 1024 * 1024                  # after re-encoding
SCREENSHOT_QUALITY = 90                                  # small text stays readable
SCREENSHOT_PIXELS = 15_000_000                           # a 5K screen fits
MAX_SIDE = 16_383                                        # WebP's limit
_DATA_URL = re.compile(r"^data:(image/(?:png|jpeg|webp));base64,([A-Za-z0-9+/=\s]+)$")


class InvalidScreenshot(ValueError):
    pass


def _fit_webp(image):
    """Scale down what WebP can't hold, and what would keep a request busy for long."""
    width, height = image.size
    scale = min(1, MAX_SIDE / max(width, height), (SCREENSHOT_PIXELS / (width * height)) ** 0.5)
    return image if scale == 1 else image.resize((max(1, int(width * scale)), max(1, int(height * scale))))


def _webp(image):
    """WebP bytes; a picture with too much detail for the encoder is saved at half size."""
    for attempt in (image, image.reduce(2)):
        try:
            return webp_bytes(attempt, SCREENSHOT_QUALITY, method=0)
        except ValueError:                               # Pillow: "encoding error 6"
            continue
    raise InvalidImage("can't be encoded")


def decode_screenshot(data_url, now=None):
    """An attachment dict from a `data:image/...;base64,` URL, or InvalidScreenshot. The picture is decoded and saved
    again as WebP, so staff never open the uploaded file itself (ASVS V5.4.3) and its metadata is gone."""
    match = _DATA_URL.match(data_url or "") if isinstance(data_url, str) else None
    if not match or len(match.group(2)) > MAX_SCREENSHOT * 4 // 3 + 8:
        raise InvalidScreenshot("not a PNG, JPEG or WebP data URL of at most 2 MB")
    try:
        data = base64.b64decode(match.group(2), validate=False)
    except (binascii.Error, ValueError) as exc:
        raise InvalidScreenshot("bad base64") from exc
    if not data or len(data) > MAX_SCREENSHOT:
        raise InvalidScreenshot("not a PNG, JPEG or WebP image of at most 2 MB")
    try:
        data = _webp(clean_image(data, match.group(1), _fit_webp))
    except InvalidImage as exc:
        raise InvalidScreenshot(str(exc)) from exc
    if len(data) > MAX_STORED_SCREENSHOT:
        raise InvalidScreenshot("too large after re-encoding")
    return {"_id": new_id(), "content_type": "image/webp", "size": len(data), "data": data, "at": now or utcnow()}


def new_ref():
    return "T" + "".join(secrets.choice(_REF_ALPHABET) for _ in range(5))


def create_ticket(db, *, email, subject, body, type="support", source="widget", user=None, name=None,
                  context=None, attachments=None, now=None, link_account=True):
    """Store a new ticket and return it. `user` (a user doc) links it to an account; without it the account with
    that address is linked, unless `link_account` is False (unverified inbound mail, SF-019)."""
    if type not in TYPES or source not in SOURCES:
        raise ValueError("unknown ticket type or source")
    now = now or utcnow()
    email = normalize_email(email or (user or {}).get("email") or "")
    if user is None and email and link_account:
        user = db.users.find_one({"email": email}, {"_id": 1, "name": 1, "email": 1})
    ticket = {
        "_id": new_id(), "ref": new_ref(), "user_id": (user or {}).get("_id"), "email": email,
        "name": (name or (user or {}).get("name") or "")[:100], "type": type, "source": source,
        "subject": (subject or "").strip()[:MAX_SUBJECT], "status": "open", "assignee": None,
        "context": {k: str(v)[:200] for k, v in (context or {}).items() if k in CONTEXT_KEYS and v is not None},
        "messages": [{"_id": new_id(), "from": "user", "author": None, "body": (body or "")[:MAX_BODY], "at": now,
                      "emailed": False}],
        "attachments": list(attachments or []), "created_at": now, "updated_at": now, "last_message_at": now,
    }
    db[COLLECTION].insert_one(ticket)
    count("domain_events_total", event="support_ticket_opened")        # OB-11
    return ticket


def support_email():
    configured = current_app.config.get("support_email")
    if configured:
        return configured
    sender = current_app.config.get("email_from") or "no-reply@coresync.me"
    return "support@" + sender.rsplit("@", 1)[-1].strip(" >")


def help_link():
    return (current_app.config.get("app_base_url") or "http://localhost:3000").rstrip("/") + "/help"


def reply_message_id(ticket_id, message_id):
    """Message-ID of a staff reply: the inbound mailbox (I-11.13) finds the ticket from it in In-Reply-To/References."""
    return f"<support.{ticket_id}.{message_id}@{support_email().rsplit('@', 1)[-1].strip(' >')}>"


def send_reply(ticket, body, lang=None, message_id=None):
    """Email a staff reply to the ticket's address (queued; never raises). With `message_id` (the stored message's
    Message-ID) the email threads: it answers the user's last email and the user's answer comes back to the ticket."""
    from email_delivery.outbox import send_email_later
    params = {"name": ticket.get("name") or ticket["email"].split("@")[0], "ticket_subject": ticket["subject"] or "—",
              "ticket_ref": ticket["ref"], "reply": body, "link": help_link()}
    headers = {"Reply-To": support_email()}
    if message_id:
        headers["Message-ID"] = message_id
    thread = [m["message_id"] for m in ticket.get("messages") or [] if m.get("message_id")]
    if thread:
        headers["In-Reply-To"] = thread[-1]
        headers["References"] = " ".join(thread[-10:])
    send_email_later("support_reply", ticket["email"], lang or "en", params, category="transactional",
                     headers=headers)
