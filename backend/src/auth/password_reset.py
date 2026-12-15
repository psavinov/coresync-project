"""Forgotten-password reset (plans/11 I-05.06)."""
import json

from flask import Blueprint

from auth.email_tokens import consume_token, create_token, peek_token, revoke_tokens
from auth.sessions import end_sessions, revoke_all_sessions
from auth.verification import INVALID_LINK, app_link
from db.connection import get_db
from decorator.returns_json import returns_json
from email_delivery.outbox import send_email_later
from util.http import error, json_body
from util.logging_setup import security_event
from util.passwords import hash_password, password_problem, problem_code
from util.rate_limit import hit as rate_limit_hit, rate_limit
from util.time_util import format_email_date, utcnow
from util.users import find_user_by_email, normalize_email

bp = Blueprint("password_reset", __name__)

# Same answer whether or not the address has an account (no user enumeration).
# SF-014: reset emails per account per hour, whatever the client IP.
RESET_MAILS_LIMIT, RESET_MAILS_WINDOW = 3, 3600

SENT = json.dumps({"sent": True, "message": "If an account exists for this email, we sent a link to reset the password."})


def set_password(user, new_password, keep_session_id=None):
    """Store a new password, end every session (except `keep_session_id`) and notify the user.

    Bumping token_version invalidates every access token; a kept session needs a new one."""
    hashed = hash_password(new_password)
    get_db().users.update_one({"_id": user["_id"]},
                              {"$set": {"password": hashed}, "$inc": {"token_version": 1}})
    if keep_session_id:
        others = get_db().sessions.find({"user_id": user["_id"], "_id": {"$ne": keep_session_id}}, {"_id": 1})
        end_sessions(user["_id"], [s["_id"] for s in others])   # SF-002: their devices and streams go too
    else:
        revoke_all_sessions(user["_id"])
    revoke_tokens(user["_id"], "reset_password")
    from auth.email_change import clear_pending_email
    clear_pending_email(user["_id"])          # B-018: securing the account stops a pending email change
    lang = user.get("language") or "en"
    send_email_later("password_changed", user["email"], lang,
                     {"name": user.get("name") or "", "time": format_email_date(utcnow(), lang, with_time=True),
                      "link": app_link("/forgot-password")}, category="security")
    from notifications import producers       # I-08.18
    producers.password_changed(user["_id"])


@bp.route("/auth/forgot", methods=["POST"])
@rate_limit(5, 600, "forgot_password")
@returns_json
def forgot_password():
    email = normalize_email(json_body().get("email"))
    user = find_user_by_email(email) if email else None
    # SF-014: per account, whatever the client IP; past the cap the mail is dropped and the answer stays the same.
    if user is not None and not rate_limit_hit(("forgot_account", user["_id"]), RESET_MAILS_LIMIT, RESET_MAILS_WINDOW):
        security_event("password_reset_requested", user["_id"])    # SF-031 (existing accounts only; the answer is the same)
        raw = create_token(user["_id"], "reset_password")
        send_email_later("reset_password", user["email"], user.get("language") or "en",
                         {"name": user.get("name") or "", "link": app_link(f"/reset-password?token={raw}")},
                         category="security")
    return SENT


@bp.route("/auth/reset/check", methods=["POST"])
@rate_limit(20, 600, "reset_check")
@returns_json
def check_reset_link():
    """B-063: is this reset link still usable? Read-only (the token isn't consumed); the dialog asks before showing
    the form, so a used or broken link says so at once. The token travels in the body, never in a URL."""
    doc = peek_token(json_body().get("token"), "reset_password")
    if doc is None or get_db().users.count_documents({"_id": doc["user_id"]}, limit=1) == 0:
        return error(400, INVALID_LINK, code="INVALID_LINK")
    return json.dumps({"valid": True})


@bp.route("/auth/reset", methods=["POST"])
@rate_limit(10, 600, "reset_password")
@returns_json
def reset_password():
    body = json_body()
    password = body.get("password")
    if not isinstance(password, str) or not password:
        return error(400, "Password is required.", code="PASSWORD_REQUIRED")
    # Validate before consuming, so a weak password doesn't burn the link.
    doc = peek_token(body.get("token"), "reset_password")
    user = get_db().users.find_one({"_id": doc["user_id"]}) if doc else None
    if user is not None:
        problem = password_problem(password, (user.get("name"), user.get("email")))
        if problem:
            return error(400, problem, code=problem_code(problem))
    doc = consume_token(body.get("token"), "reset_password")
    if doc is None or user is None or doc["user_id"] != user["_id"]:
        return error(400, INVALID_LINK, code="INVALID_LINK")
    set_password(user, password)
    security_event("password_reset_completed", user["_id"])
    from util.google_auth import unbind_google_account
    unbind_google_account(get_db(), user["_id"])      # SF-046: the address is proven; the next Google login binds anew
    # Clicking the emailed link also proves the user owns the address.
    get_db().users.update_one({"_id": user["_id"]}, {"$set": {"email_verified": True}})
    return json.dumps({"reset": True})

