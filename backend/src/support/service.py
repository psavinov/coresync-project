"""Support tickets (I-14.11, plans/14 §14.4): one place for feedback, bug reports, feature requests and support mail.

Collection `support_tickets`:

    {_id (uuid), ref ("T7K2Q9": short, shown in email subjects), user_id (or None), email, name,
     type: "feedback" | "bug" | "feature" | "support", source: "widget" | "email" | "admin",
     subject, status: "open" | "pending" | "resolved" | "closed", assignee (staff user id or None),
     context: {app_version, route, locale, theme, request_id},     # no PII beyond the user id
     messages: [{_id, from: "user" | "staff", author (staff user id for replies), body, at, emailed}],
     created_at, updated_at, last_message_at}

Tickets are created by `create_ticket` (the in-app widget I-14.12, the inbound mailbox I-11.13); staff work them
through the admin API (`support/admin_controller.py`). A staff reply is emailed to the ticket's address
(`support_reply` template) with Reply-To set to SUPPORT_EMAIL. Tickets belong to the user: exported with their data
and erased with the account (`util/account_deletion.OWNED_BY_USER_ID`).
"""
import secrets

from flask import current_app

from db.model.base import new_id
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


def new_ref():
    return "T" + "".join(secrets.choice(_REF_ALPHABET) for _ in range(5))


def create_ticket(db, *, email, subject, body, type="support", source="widget", user=None, name=None,
                  context=None, now=None):
    """Store a new ticket and return it. `user` (a user doc) links it to an account."""
    if type not in TYPES or source not in SOURCES:
        raise ValueError("unknown ticket type or source")
    now = now or utcnow()
    email = normalize_email(email or (user or {}).get("email") or "")
    if user is None and email:
        user = db.users.find_one({"email": email}, {"_id": 1, "name": 1, "email": 1})
    ticket = {
        "_id": new_id(), "ref": new_ref(), "user_id": (user or {}).get("_id"), "email": email,
        "name": (name or (user or {}).get("name") or "")[:100], "type": type, "source": source,
        "subject": (subject or "").strip()[:MAX_SUBJECT], "status": "open", "assignee": None,
        "context": {k: str(v)[:200] for k, v in (context or {}).items() if k in CONTEXT_KEYS and v is not None},
        "messages": [{"_id": new_id(), "from": "user", "author": None, "body": (body or "")[:MAX_BODY], "at": now,
                      "emailed": False}],
        "created_at": now, "updated_at": now, "last_message_at": now,
    }
    db[COLLECTION].insert_one(ticket)
    return ticket


def support_email():
    configured = current_app.config.get("support_email")
    if configured:
        return configured
    sender = current_app.config.get("email_from") or "no-reply@coresync.me"
    return "support@" + sender.rsplit("@", 1)[-1].strip(" >")


def help_link():
    return (current_app.config.get("app_base_url") or "http://localhost:3000").rstrip("/") + "/help"


def send_reply(ticket, body, lang=None):
    """Email a staff reply to the ticket's address (queued; never raises)."""
    from email_delivery.outbox import send_email_later
    params = {"name": ticket.get("name") or ticket["email"].split("@")[0], "ticket_subject": ticket["subject"] or "—",
              "ticket_ref": ticket["ref"], "reply": body, "link": help_link()}
    send_email_later("support_reply", ticket["email"], lang or "en", params, category="transactional",
                     headers={"Reply-To": support_email()})
