"""Support view of an account and safe fixes (BR-15).

Staff with `admin.access` help a tester without seeing their values, goals, actions or notes. Every call needs a
`reason` (3–500 characters: the ticket id or what the person asked) and writes an audit entry with it.

| Endpoint | What |
|----------|------|
| `GET /api/v1/admin/accounts?email=&reason=` | Account state: sign-in methods, verification, plan, flags, sessions, email delivery, tickets and recent error groups. Never content |
| `POST /api/v1/admin/users/<id>/verification-email` `{reason}` | Send a fresh verification link (only while the address is unconfirmed) |
| `DELETE /api/v1/admin/users/<id>/mfa?reason=` | Turn two-step off after checking who's asking (support runbook): ends every session; the user is emailed |
"""
import json
import logging

from flask import Blueprint, current_app, g, request

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac.admin import admin_required, record
from util.http import error, json_body, not_found
from util.logging_setup import security_event, user_hash
from util.users import find_user_by_email

bp = Blueprint("support_accounts", __name__)
PREFIX = "/api/v1/admin"
REASON_REQUIRED = "Say why you're looking (ticket id or the person's request), 3-500 characters."
RECENT_ERRORS = 10


def _reason(value):
    reason = (value or "").strip() if isinstance(value, str) else ""
    return reason[:500] if len(reason) >= 3 else None


def _iso(value):
    return value.isoformat() + "Z" if hasattr(value, "isoformat") else None


def account_summary(db, user):
    """What support may see: state and settings, no content."""
    from auth import mfa
    from email_delivery import bounces
    from flags.service import evaluate_all
    from rbac.service import entitlements
    from support.service import COLLECTION as TICKETS
    user_id = user["_id"]
    hashes = [user_hash(user_id, key) for key in (current_app.config.get("secret_key"),
                                                   current_app.config.get("secret_key_previous")) if key]
    errors = [{"fingerprint": e["_id"], "source": e.get("source"), "type": e.get("type"), "count": e.get("count"),
               "last_seen": _iso(e.get("last_seen")), "route": (e.get("last") or {}).get("route"),
               "request_id": (e.get("last") or {}).get("request_id")}
              for e in db.error_events.find({"last.user": {"$in": hashes}}).sort("last_seen", -1).limit(RECENT_ERRORS)]
    tickets = list(db[TICKETS].find({"user_id": user_id}, {"status": 1}))
    return {
        "id": user_id,
        "created": _iso(user.get("create_date")),
        "language": user.get("language"),
        "sign_in": {"password": bool(user.get("password")), "google": user.get("source") == "google",
                    "passkeys": db.passkeys.count_documents({"user_id": user_id}),
                    "two_step": mfa.status(user)},
        "email": {"verified": bool(user.get("email_verified")), "undeliverable": bool(bounces.is_undeliverable(user)),
                  "pending_change": bool(user.get("pending_email"))},
        "plan": list(entitlements(user_id, db=db).roles),
        "flags": evaluate_all(user, db),
        "cohorts": list(user.get("cohorts") or []),
        "invite_code": user.get("invite_code"),
        "sessions": db.sessions.count_documents({"user_id": user_id}),
        "social_suspended_until": _iso(user.get("social_suspended_until")),
        "tickets": {"total": len(tickets), "open": sum(t.get("status") in ("open", "pending") for t in tickets)},
        "recent_errors": errors,
    }


@bp.route(f"{PREFIX}/accounts", methods=["GET"])
@returns_json
@admin_required()
def lookup_account():
    reason = _reason(request.args.get("reason"))
    if not reason:
        return error(400, REASON_REQUIRED, code="VALIDATION_ERROR", fields={"reason": REASON_REQUIRED})
    db = get_db()
    user = find_user_by_email(request.args.get("email") or "")
    if not user:
        return not_found("User")
    record(db, "account.lookup", "user", user["_id"], None, {"reason": reason})
    return json.dumps(account_summary(db, user))


def _target(db, user_id):
    return db.users.find_one({"_id": user_id})


@bp.route(f"{PREFIX}/users/<user_id>/verification-email", methods=["POST"])
@returns_json
@admin_required()
def resend_verification(user_id):
    from auth.verification import send_verification_email
    reason = _reason(json_body().get("reason"))
    if not reason:
        return error(400, REASON_REQUIRED, code="VALIDATION_ERROR", fields={"reason": REASON_REQUIRED})
    db = get_db()
    user = _target(db, user_id)
    if user is None:
        return not_found("User")
    if user.get("email_verified"):
        return error(409, "This address is already confirmed.", code="CONFLICT")
    send_verification_email(user)
    record(db, "account.verification_resent", "user", user_id, None, {"reason": reason})
    return json.dumps({"sent": True})


@bp.route(f"{PREFIX}/users/<user_id>/mfa", methods=["DELETE"])
@returns_json
@admin_required()
def reset_two_step(user_id):
    """For a person locked out without recovery codes, once their identity is checked (docs/runbooks/support-tickets.md).
    Two-step goes off, every session ends (an intruder too), and the account address gets the usual security email."""
    from auth import mfa
    from auth.sessions import revoke_all_sessions
    reason = _reason(request.args.get("reason"))
    if not reason:
        return error(400, REASON_REQUIRED, code="VALIDATION_ERROR", fields={"reason": REASON_REQUIRED})
    db = get_db()
    user = _target(db, user_id)
    if user is None:
        return not_found("User")
    if user_id == g.current_user["_id"]:
        return error(409, "Use your own security settings.", code="OWN_SESSIONS")
    if not mfa.is_enabled(user):
        return error(409, "Two-step verification is off.", code="MFA_NOT_ENABLED")
    db.users.update_one({"_id": user_id}, {"$unset": {"mfa": "", "mfa_pending": ""}, "$inc": {"token_version": 1}})
    ended = db.sessions.count_documents({"user_id": user_id})
    revoke_all_sessions(user_id)
    mfa._notify("mfa_disabled", user_id)
    record(db, "account.mfa_reset", "user", user_id, None, {"reason": reason, "sessions": ended})
    security_event("staff_mfa_reset", user_id, level=logging.WARNING, by=g.current_user["_id"])
    return json.dumps({"two_step": False, "sessions_ended": ended})
