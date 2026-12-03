"""Recent-authentication requirement (I-07.08, plans/07 §7.6).

Admin and other sensitive endpoints need an access token from a login within the last `minutes`. The token's
`auth_time` claim is the original login time (the session's `created_at`) and is kept across refreshes
(auth/tokens.py), so a long-lived refresh cookie on its own can't pass this check: the user has to log in again.

    @bp.route(...)
    @returns_json
    @requires_recent_auth(minutes=15)
    def handler(): ...          # g.current_user is set, as with @token_required

401 `REAUTH_REQUIRED` (with `max_age_minutes`) when the login is too old or the token has no `auth_time`;
plain 401 `UNAUTHORIZED` for a missing/invalid token. Refreshing does not help with REAUTH_REQUIRED: clients
should send the user to log in again.
"""
import logging
import time
from functools import wraps

from flask import g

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


def requires_recent_auth(minutes=DEFAULT_MINUTES):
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
            if not is_recent(claims, minutes):
                security_event("reauth_required", user["_id"], level=logging.INFO, max_age_minutes=minutes)
                return error(401, "Please log in again to continue.", code="REAUTH_REQUIRED",
                             max_age_minutes=minutes)
            g.current_user = user
            return f(*args, **kwargs)
        return decorated
    return wrap
