"""Refresh sessions in an httpOnly cookie (plans/03-cookie-session-plan.md).

The browser holds `__Secure-cs_refresh=<session_id>.<secret>` (HttpOnly, Secure,
SameSite, Path=/auth). Only sha256(secret) is stored. Every refresh rotates
the secret. Presenting an already-rotated secret outside a short grace period
means the cookie was stolen and replayed, so the whole session is revoked.

Cookie name (B-024, ASVS V3.3.1): `__Secure-` stops a sibling subdomain or a plain-HTTP response from planting a
cookie of the same name. Not `__Host-`, which would need `Path=/` (the cookie is scoped to /auth). Dev mode over plain
HTTP (`cookie_secure` off) keeps the unprefixed `cs_refresh`, since browsers refuse a `__Secure-` cookie without
`Secure`. Cookies set before B-024 are still read until LEGACY_COOKIE_UNTIL (one 168 h session past the release) and
are replaced by the prefixed one on their next refresh.

"Remember me" (I-05.22): a session started with `remember=False` is not `persistent`: its cookie has no Max-Age (the
browser drops it when it closes) and the server ends it `session_short_max_age_hours` after login anyway, since
browsers that restore the last session keep session cookies. Sessions without the field are persistent.
"""
import datetime
import hashlib
import hmac
import logging
import secrets

from flask import after_this_request, current_app, g, request

from auth.tokens import AuthError
from db.connection import get_db
from db.model.base import new_id
from util.logging_setup import security_event
from util.time_util import utcnow

log = logging.getLogger(__name__)

COOKIE_NAME = "__Secure-cs_refresh"
PLAIN_COOKIE_NAME = "cs_refresh"
LEGACY_COOKIE_UNTIL = datetime.datetime(2027, 1, 7)       # naive UTC, like utcnow()
# I-15.01: the SPA refreshes under /api/v1/auth; /auth stays set while the old paths are aliases (one release),
# so older tabs and the one-time fallback in the SPA keep their session. Drop "/auth" with LEGACY_API_PATHS=off.
COOKIE_PATHS = ("/api/v1/auth", "/auth")
COOKIE_PATH = COOKIE_PATHS[0]
CSRF_HEADER = "X-CoreSync-Client"
# Two tabs may refresh at the same moment with the same cookie; accept the
# previous secret briefly instead of treating that as replay.
ROTATION_GRACE = datetime.timedelta(seconds=30)

# I-15.09: native apps get the refresh token in the response body (POST /api/v1/auth/token) instead of the cookie.
# `/auth/token` sets `g.token_client` ("ios" | "android") for the request; the session records it, and a session is
# only ever refreshed over the transport it was created with (a mobile token in a cookie, or a browser cookie value
# in a body, is refused). The freshly issued value is left in `g.issued_refresh` for the endpoint to return.
MOBILE_CLIENTS = ("ios", "android")


def body_transport():
    return getattr(g, "token_client", None) in MOBILE_CLIENTS


def _deliver(value, expires_at, persistent=True):
    """Hand the new refresh value to the client: the cookie for browsers, `g.issued_refresh` for native apps."""
    if body_transport():
        g.issued_refresh = {"refresh_token": value, "refresh_expires_at": expires_at}
    else:
        _schedule_cookie(value, expires_at, persistent)


def _hash(secret):
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def cookie_name():
    return COOKIE_NAME if current_app.config.get("cookie_secure", True) else PLAIN_COOKIE_NAME


def _max_age(persistent=True):
    if not persistent:
        return datetime.timedelta(hours=float(current_app.config.get("session_short_max_age_hours", 12)))
    return datetime.timedelta(hours=float(current_app.config.get("session_max_age_hours", 168)))


def is_persistent(session):
    return session.get("persistent", True) is not False


def remember_requested(value):
    """The login's "remember me" choice (I-05.22): only an explicit `false` makes a browser-session login, so clients
    that don't send it (native apps, older SPAs) keep the long session."""
    return value is not False


def remember_from_body():
    """`remember` from an optional JSON body (password login sends Basic credentials and may send no body at all)."""
    body = request.get_json(silent=True)
    return remember_requested(body.get("remember") if isinstance(body, dict) else None)


def _schedule_cookie(value, expires_at, persistent=True):
    """Set (or clear, with value=None) the refresh cookie on the outgoing response. Not persistent: no Max-Age, so the
    browser keeps it only until it closes (I-05.22)."""
    config = current_app.config

    @after_this_request
    def apply(response):
        name = cookie_name()
        for path in COOKIE_PATHS:
            common = dict(path=path, domain=config.get("cookie_domain") or None,
                          secure=config.get("cookie_secure", True), httponly=True,
                          samesite=config.get("cookie_samesite", "Lax"))
            if value is None:
                response.delete_cookie(name, **common)
            elif persistent:
                max_age = max(int((expires_at - utcnow()).total_seconds()), 0)
                response.set_cookie(name, value, max_age=max_age, **common)
            else:
                response.set_cookie(name, value, **common)
            if name != PLAIN_COOKIE_NAME and PLAIN_COOKIE_NAME in request.cookies:
                response.delete_cookie(PLAIN_COOKIE_NAME, **common)    # pre-B-024 cookie, now replaced
        return response


def clear_cookie():
    if not body_transport():
        _schedule_cookie(None, None)


def create_session(user_doc, remember=True):
    """Start a session for the user; sets the cookie and returns the session document. `remember=False` (browsers
    only: native apps keep their token) makes a browser-session login with the short lifetime (I-05.22)."""
    now = utcnow()
    persistent = bool(remember) or body_transport()
    secret = secrets.token_urlsafe(32)
    session = {
        "_id": new_id(),
        "user_id": user_doc["_id"],
        "current_hash": _hash(secret),
        "previous_hash": None,
        "rotated_at": None,
        "created_at": now,
        "last_used_at": now,
        "expires_at": now + _max_age(persistent),
        "user_agent": (request.headers.get("User-Agent") or "")[:200],
    }
    if not persistent:
        session["persistent"] = False
    if body_transport():
        session["client"] = g.token_client                          # I-15.09: refreshed via /auth/token only
    get_db().sessions.insert_one(session)
    from util.retention import touch            # I-13.12: activity for the retention schedule
    touch(get_db(), user_doc["_id"], now)
    _deliver(f"{session['_id']}.{secret}", session["expires_at"], persistent)
    return session


def _parse(raw):
    session_id, _, secret = (raw if isinstance(raw, str) else "").partition(".")
    if not session_id or not secret:
        return None, None
    return session_id, secret


def _parse_cookie():
    name = cookie_name()
    raw = request.cookies.get(name, "")
    if not raw and name != PLAIN_COOKIE_NAME and utcnow() < LEGACY_COOKIE_UNTIL:
        raw = request.cookies.get(PLAIN_COOKIE_NAME, "")
    session_id, _, secret = raw.partition(".")
    if not session_id or not secret:
        return None, None
    return session_id, secret


def rotate_session(refresh_token=None):
    """Validate the refresh cookie (or, for native apps, `refresh_token` from the body) and rotate it.
    Returns (user, session). Raises AuthError."""
    mobile = body_transport()
    session_id, secret = _parse(refresh_token) if mobile else _parse_cookie()
    if not session_id:
        raise AuthError("Not logged in.")

    sessions = get_db().sessions
    session = sessions.find_one({"_id": session_id})
    if session is not None and bool(session.get("client")) != mobile:
        raise AuthError("Not logged in.")                 # wrong transport for this session (I-15.09)
    now = utcnow()
    if session is None or session["expires_at"] <= now:
        if session is not None:
            _drop_devices([session_id])
            sessions.delete_one({"_id": session_id})
        clear_cookie()
        raise AuthError("Session expired, please log in again.")

    presented = _hash(secret)
    if hmac.compare_digest(presented, session["current_hash"]):
        new_secret = secrets.token_urlsafe(32)
        result = sessions.update_one({"_id": session_id, "current_hash": session["current_hash"]}, {"$set": {
            "previous_hash": session["current_hash"], "current_hash": _hash(new_secret),
            "rotated_at": now, "last_used_at": now,
        }})
        # Lost a race with a concurrent refresh: that response sets the new cookie.
        if result.modified_count:
            _deliver(f"{session_id}.{new_secret}", session["expires_at"], is_persistent(session))
        elif mobile:
            raise AuthError("Refresh already in progress, please retry.")
    elif (session.get("previous_hash") and hmac.compare_digest(presented, session["previous_hash"])
          and session.get("rotated_at") and now - session["rotated_at"] <= ROTATION_GRACE):
        if mobile:
            # A native app retrying after a lost response (flaky network) has no other copy of the new token: issue
            # another one. A replay by someone else still surfaces: the loser's next refresh is a reuse → revoked.
            new_secret = secrets.token_urlsafe(32)
            sessions.update_one({"_id": session_id}, {"$set": {"current_hash": _hash(new_secret), "last_used_at": now}})
            _deliver(f"{session_id}.{new_secret}", session["expires_at"])
        else:
            # Concurrent refresh from another tab: the other response carries the new cookie.
            sessions.update_one({"_id": session_id}, {"$set": {"last_used_at": now}})
    else:
        log.warning("Refresh token reuse detected for session %s (user %s); revoking it.",
                    session_id, session["user_id"])
        security_event("refresh_token_reused", session["user_id"], level=logging.WARNING)   # OB-03: stolen-token signal
        _drop_devices([session_id])
        sessions.delete_one({"_id": session_id})
        clear_cookie()
        raise AuthError("Session has been revoked, please log in again.")

    user = get_db().users.find_one({"_id": session["user_id"]})
    if user is None:
        sessions.delete_one({"_id": session_id})
        clear_cookie()
        raise AuthError("Session expired, please log in again.")
    from util.retention import touch            # I-13.12
    touch(get_db(), user["_id"], now)
    return user, session


def revoke_refresh_token(refresh_token):
    """Native-app logout (I-15.09): end the session the token belongs to. Only a current or just-rotated secret
    counts, so a guessed session id can't log anyone out. Returns True when a session ended."""
    session_id, secret = _parse(refresh_token)
    if not session_id:
        return False
    session = get_db().sessions.find_one({"_id": session_id, "client": {"$in": list(MOBILE_CLIENTS)}})
    if session is None:
        return False
    presented = _hash(secret)
    if not (hmac.compare_digest(presented, session["current_hash"])
            or (session.get("previous_hash") and hmac.compare_digest(presented, session["previous_hash"]))):
        return False
    _end_session(session_id)
    return True


def _drop_devices(session_ids):
    from devices.service import drop_sessions          # I-15.10: a signed-out device gets no pushes
    drop_sessions(get_db(), session_ids)


def _end_session(session_id):
    _drop_devices([session_id])
    session = get_db().sessions.find_one_and_delete({"_id": session_id})
    if session:                                          # I-08.10: this session's event streams close
        from notifications.service import publish_control
        publish_control(session["user_id"], "session.revoked", {"session_id": session_id})


def has_refresh_cookie():
    return _parse_cookie()[0] is not None


def revoke_current_session():
    session_id, _ = _parse_cookie()
    if session_id:
        _drop_devices([session_id])
        session = get_db().sessions.find_one_and_delete({"_id": session_id})
        if session:                                          # I-08.10: this session's event streams close
            from notifications.service import publish_control
            publish_control(session["user_id"], "session.revoked", {"session_id": session_id})
    clear_cookie()


def end_sessions(user_id, session_ids):
    """End some of the user's sessions: their push devices go and their event streams close, as on logout (SF-002).
    Returns how many sessions ended."""
    ids = [s for s in session_ids if s]
    if not ids:
        return 0
    _drop_devices(ids)
    ended = get_db().sessions.delete_many({"_id": {"$in": ids}, "user_id": user_id}).deleted_count
    from notifications.service import publish_control   # I-08.10: only those sessions' streams close
    for session_id in ids:
        publish_control(user_id, "session.revoked", {"session_id": session_id})
    return ended


def revoke_all_sessions(user_id):
    from util.logging_setup import security_event      # SF-031
    security_event("sessions_revoked_all", user_id)
    _drop_devices([s["_id"] for s in get_db().sessions.find({"user_id": user_id}, {"_id": 1})])
    get_db().sessions.delete_many({"user_id": user_id})
    from notifications.service import publish_control   # I-08.03: open event streams close (I-08.10)
    publish_control(user_id, "session.revoked", {"all": True})


def session_is_active(session_id, user_id):
    session = get_db().sessions.find_one({"_id": session_id, "user_id": user_id}, {"expires_at": 1})
    return session is not None and session["expires_at"] > utcnow()


def require_same_origin_client():
    """CSRF defence for cookie-authenticated endpoints. Raises AuthError (-> 403 by caller)."""
    if not request.headers.get(CSRF_HEADER):
        raise AuthError(f"Missing {CSRF_HEADER} header.")
    origin = request.headers.get("Origin")
    allowed = current_app.config.get("cors_origins", "*")
    if origin and allowed != "*" and origin not in allowed:
        raise AuthError("Origin not allowed.")
