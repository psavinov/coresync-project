"""Email change with confirmation (B-018, threat model A13).

`PATCH /users/:id` with a new address no longer switches it. Instead:

1. the new address is stored as `pending_email` and gets a `change_email` link (`/confirm-email?token=…`);
2. the **current** address is told at once (`email_change_requested`), with a one-click cancel link
   (`/cancel-email-change?token=…`) and a pointer to reset the password;
3. the account keeps its current address (login, password reset, notifications) until the link is used;
4. on confirmation the address switches (verified), and the old address gets `email_changed`.

A password change or reset cancels a pending change (the owner securing the account stops the attacker's change).
Re-authentication for the request itself comes with I-13.06.
"""
import json

from flask import Blueprint
from pymongo.errors import DuplicateKeyError

from auth.email_tokens import consume_token, create_token, revoke_tokens
from auth.verification import INVALID_LINK, app_link
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from email_delivery.outbox import send_email_later
from util.http import error, json_body
from util.logging_setup import security_event
from util.rate_limit import rate_limit
from util.time_util import format_email_date, utcnow
from util.users import find_user_by_email, normalize_email

bp = Blueprint("email_change", __name__)

EMAIL_TAKEN = "User with this email already exists, please login instead."
SUPPORT_EMAIL = "security@coresync.me"


def _now_text(lang):
    return format_email_date(utcnow(), lang, with_time=True)


def request_email_change(user, new_email):
    """Start (or restart) a change of `user`'s address to `new_email` (already normalised and validated)."""
    db = get_db()
    old_email = user["email"]
    db.users.update_one({"_id": user["_id"]}, {"$set": {
        "pending_email": new_email,
        "pending_email_requested_at": utcnow(),
    }})
    security_event("email_change_requested", user["_id"])      # SF-031
    confirm = create_token(user["_id"], "change_email", data={"email": new_email, "old": normalize_email(old_email)})
    cancel = create_token(user["_id"], "cancel_email_change", data={"email": new_email})
    lang = user.get("language") or "en"
    name = user.get("name") or ""
    # SF-014: the new address isn't confirmed yet, so its mail carries no free text from the account (name).
    send_email_later("confirm_email_change", new_email, lang,
                     {"new_email": new_email, "link": app_link(f"/confirm-email?token={confirm}")},
                     category="security")
    send_email_later("email_change_requested", old_email, lang,
                     {"name": name, "new_email": new_email, "old_email": old_email, "time": _now_text(lang),
                      "link": app_link(f"/cancel-email-change?token={cancel}"),
                      "reset_link": app_link("/forgot-password")},
                     category="security")


def clear_pending_email(user_id, db=None):
    """Drop a pending change and its links. Returns True if there was one."""
    db = db if db is not None else get_db()
    result = db.users.update_one({"_id": user_id, "pending_email": {"$exists": True}},
                                 {"$unset": {"pending_email": "", "pending_email_requested_at": ""}})
    revoke_tokens(user_id, "change_email", db=db)
    revoke_tokens(user_id, "cancel_email_change", db=db)
    return result.modified_count > 0


@bp.route("/auth/email-change/confirm", methods=["POST"])
@rate_limit(10, 60, "email_change_confirm")
@returns_json
def confirm_email_change():
    """Public: the link may be opened in another browser than the one that's logged in."""
    db = get_db()
    doc = consume_token(json_body().get("token"), "change_email")
    if doc is None:
        return error(400, INVALID_LINK, code="INVALID_LINK")
    user = db.users.find_one({"_id": doc["user_id"]})
    new_email, old_email = doc["data"].get("email"), doc["data"].get("old")
    # The link only confirms the change it was sent for, from the address the account still has.
    if (user is None or user.get("pending_email") != new_email
            or normalize_email(user.get("email")) != old_email):
        return error(400, INVALID_LINK, code="INVALID_LINK")
    existing = find_user_by_email(new_email)
    if existing and existing["_id"] != user["_id"]:
        return error(400, EMAIL_TAKEN, code="EMAIL_TAKEN")
    try:
        db.users.update_one({"_id": user["_id"]}, {
            "$set": {"email": new_email, "email_verified": True, "soft_bounces": 0},
            # SF-046: the Google account was bound to the old address; the new one binds at its first Google login
            "$unset": {"pending_email": "", "pending_email_requested_at": "", "email_status": "", "google_sub": ""},
        })
    except DuplicateKeyError:
        return error(400, EMAIL_TAKEN, code="EMAIL_TAKEN")
    security_event("email_change_confirmed", user["_id"])
    revoke_tokens(user["_id"], "cancel_email_change", db=db)
    revoke_tokens(user["_id"], "verify_email", db=db)        # links for the old address are void
    revoke_tokens(user["_id"], "reset_password", db=db)
    lang = user.get("language") or "en"
    send_email_later("email_changed", user["email"], lang,
                     {"name": user.get("name") or "", "new_email": new_email, "time": _now_text(lang),
                      "support_email": SUPPORT_EMAIL}, category="security")
    from notifications import producers       # I-08.18: in-app security alert too
    producers.email_changed(user["_id"])
    return json.dumps({"email": new_email, "email_verified": True})


@bp.route("/auth/email-change/cancel", methods=["POST"])
@rate_limit(10, 60, "email_change_cancel")
@returns_json
def cancel_email_change_by_link():
    """Public: the cancel link in the notice to the current address."""
    doc = consume_token(json_body().get("token"), "cancel_email_change")
    if doc is None:
        return error(400, INVALID_LINK, code="INVALID_LINK")
    user = get_db().users.find_one({"_id": doc["user_id"]}, {"pending_email": 1})
    if user is None or user.get("pending_email") != doc["data"].get("email"):
        return error(400, INVALID_LINK, code="INVALID_LINK")
    clear_pending_email(user["_id"])
    security_event("email_change_reverted", user["_id"], via="link")
    return json.dumps({"cancelled": True})


@bp.route("/users/<user_id>/pending-email", methods=["DELETE"])
@returns_json
@token_required
def cancel_email_change(user_id):
    """Signed in: Settings › "Cancel change"."""
    cancelled = clear_pending_email(user_id)
    if cancelled:
        security_event("email_change_reverted", user_id, via="settings")
    return json.dumps({"cancelled": cancelled})
