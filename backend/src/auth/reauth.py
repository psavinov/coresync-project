"""Re-authentication for sensitive actions (I-13.06, plans/13 §13.2).

    POST /auth/reauth {password}            accounts with a password
    POST /auth/reauth {credential}          Google-only accounts (a fresh Google ID token for the same email)
                       + {code | recovery_code} when two-step verification is on

On success the current session's `reauth_at` is set to now and a new access token is returned (the usual session
response), so `auth_time` is fresh for `@requires_recent_auth` endpoints (email change, password change, account
deletion, MFA changes) and stays so across refreshes until it ages out. Failures are throttled per account.
"""
import logging

from flask import Blueprint, current_app, g

from auth import mfa
from auth.sessions import AuthError, require_same_origin_client
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.logging_setup import security_event
from util.passwords import MAX_LENGTH, verify_password
from util.rate_limit import FailureThrottle, rate_limit
from util.time_util import utcnow
from util.users import normalize_email
from util.google_auth import bind_google_account, verify_google_id_token

bp = Blueprint("reauth", __name__)

REAUTH_THROTTLE = FailureThrottle("reauth", limit=5, per_seconds=15 * 60)


def _google_matches(credential, user):
    try:
        info = verify_google_id_token(credential, current_app.config["google_client_id"])
    except ValueError:
        return False
    return (bool(info.get("email_verified")) and normalize_email(info.get("email")) == normalize_email(user.get("email"))
            and bind_google_account(get_db(), user, info))        # SF-046: the bound Google account only


@bp.route("/auth/reauth", methods=["POST"])
@rate_limit(10, 60, "reauth")
@returns_json
@token_required
def reauth():
    try:
        require_same_origin_client()
    except AuthError as exc:
        return error(403, str(exc))
    user, claims = g.current_user, g.auth_claims
    session_id = claims.get("sid")
    session = get_db().sessions.find_one({"_id": session_id, "user_id": user["_id"]}) if session_id else None
    if session is None:
        return error(401, "Session has ended, please log in again.")

    retry_after = REAUTH_THROTTLE.check(user["_id"])
    if retry_after:
        body_, status_ = error(429, "Too many requests, please try again later.", code="RATE_LIMITED")
        return body_, status_, {"Retry-After": str(retry_after)}

    body = json_body()
    password, credential = body.get("password"), body.get("credential")
    if user.get("password"):
        ok = isinstance(password, str) and len(password) <= MAX_LENGTH and verify_password(password, user["password"])
        failure = ("WRONG_PASSWORD", "Your current password is incorrect.")
    else:
        ok = isinstance(credential, str) and bool(credential) and _google_matches(credential, user)
        failure = ("REAUTH_FAILED", "We couldn't confirm it's you. Please try again.")
    if ok and mfa.is_enabled(user):
        code, recovery = body.get("code"), body.get("recovery_code")
        if not (code or recovery):
            return error(401, "Enter the code from your authenticator app.", code="MFA_REQUIRED")
        ok = mfa.verify_totp(user, code) if code else mfa.use_recovery_code(user, recovery)
        failure = ("MFA_INVALID", mfa.INVALID) if not ok else failure
    if not ok:
        REAUTH_THROTTLE.failed(user["_id"])
        security_event("reauth_failed", user["_id"], level=logging.WARNING, reason=failure[0].lower())
        return error(401 if failure[0] != "WRONG_PASSWORD" else 400, failure[1], code=failure[0])

    REAUTH_THROTTLE.succeeded(user["_id"])
    now = utcnow()
    changes = {"reauth_at": now, **({"mfa_at": now} if mfa.is_enabled(user) else {})}   # I-13.05: code checked above
    get_db().sessions.update_one({"_id": session_id}, {"$set": changes})
    security_event("reauth_succeeded", user["_id"])
    from auth.auth_controller import session_response
    return session_response(get_db().users.find_one({"_id": user["_id"]}),
                            session=get_db().sessions.find_one({"_id": session_id}))
