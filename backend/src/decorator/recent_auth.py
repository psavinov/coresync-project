"""Recent-authentication requirement (I-07.08, plans/07 §7.6).

Admin and other sensitive endpoints need an access token from a login within the last `minutes`. The token's
`auth_time` claim is the original login time (the session's `created_at`) and is kept across refreshes
(auth/tokens.py), so a long-lived refresh cookie on its own can't pass this check: the user has to log in again.

    @bp.route(...)
    @returns_json
    @requires_recent_auth(minutes=15)
    def handler(): ...          # g.current_user is set, as with @token_required

`password_field="current_password"`: a request that carries the account password in that JSON field passes (the
handler verifies the password itself, which is a re-authentication). `recent_auth_error()` is the same check inline,
for a handler that needs it only on some paths (e.g. an email change inside a profile update).
Clients get a fresh `auth_time` from `POST /auth/reauth` (auth/reauth.py, I-13.06).

401 `REAUTH_REQUIRED` (with `max_age_minutes`) when the login is too old or the token has no `auth_time`;
plain 401 `UNAUTHORIZED` for a missing/invalid token. Refreshing does not help with REAUTH_REQUIRED: clients
should send the user to log in again.
"""
import logging
import time
from functools import wraps

from flask import g, request

from auth.tokens import AuthError, authenticate
from util.http import error
from util.logging_setup import security_event

DEFAULT_MINUTES = 15
# A little slack for clock skew between the login response and this check.
SKEW_SECONDS = 30


def is_recent(claims, minutes=DEFAULT_MINUTES, now=None):
    auth_time = claims.get("auth_time")
    if isinstance(auth_time, bool) or not isinstance(auth_time, (int, float)):
        return False
    age = (now if now is not None else time.time()) - auth_time
    return -SKEW_SECONDS <= age <= minutes * 60


def reauth_error(minutes=DEFAULT_MINUTES, user_id=None):
    body, status = error(401, "Please log in again to continue.", code="REAUTH_REQUIRED", max_age_minutes=minutes)
    security_event("reauth_required", user_id, level=logging.INFO, max_age_minutes=minutes)
    return body, status


def recent_auth_error(minutes=DEFAULT_MINUTES):
    """None when the request's token is from a recent login (after @token_required), else the 401 response."""
    claims = getattr(g, "auth_claims", None) or {}
    return None if is_recent(claims, minutes) else reauth_error(minutes, (getattr(g, "current_user", None) or {}).get("_id"))


def _password_given(user, field):
    if not field or not user.get("password"):
        return False
    body = request.get_json(silent=True)
    return isinstance(body, dict) and isinstance(body.get(field), str) and bool(body[field])


def requires_recent_auth(minutes=DEFAULT_MINUTES, password_field=None):
    def wrap(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            try:
                user, claims = authenticate(with_claims=True)
            except AuthError as exc:
                return error(401, str(exc))
            if "user_id" in kwargs and user["_id"] != kwargs["user_id"]:   # someone else's account: 403 first
                security_event("authz_denied", user["_id"], level=logging.WARNING, reason="other_user")
                return error(403, "Current user is not allowed to access the requested resource.")
            if not is_recent(claims, minutes) and not _password_given(user, password_field):
                return reauth_error(minutes, user["_id"])
            g.current_user = user
            g.auth_claims = claims
            return f(*args, **kwargs)
        return decorated
    return wrap
