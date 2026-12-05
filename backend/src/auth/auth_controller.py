## Auth routes
from analytics import track
import datetime
import json
import logging

import requests as http_requests
from api_docs import api_doc
from flask import Blueprint, current_app, request
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from auth import mfa
from auth.sessions import (create_session, has_refresh_cookie, require_same_origin_client, revoke_all_sessions,
                           revoke_current_session, rotate_session)
from auth.tokens import AuthError, authenticate, issue_token
from db.connection import get_db
from storage.avatars import profile_avatar_url
from db.model.user import User
from decorator.returns_json import returns_json
from util.bot_protection import new_challenge
from util.http import error, json_body
from util.logging_setup import security_event
from util.passwords import MAX_LENGTH, hash_password, needs_rehash, verify_password
from util.rate_limit import FailureThrottle, rate_limit
from util.users import find_user_by_email, normalize_email

log = logging.getLogger(__name__)

bp = Blueprint("auth", __name__)

GRAPH_API = "https://graph.facebook.com"
HTTP_TIMEOUT = 5
# Compared against when the email is unknown so response timing doesn't reveal which emails exist.
_DUMMY_HASH = hash_password("timing-equaliser")
# B-019: failed logins per account across all IPs (the per-IP limit is on the route). Known and
# unknown emails are counted alike, so a 429 reveals nothing about which accounts exist.
LOGIN_ACCOUNT_THROTTLE = FailureThrottle("login_account", limit=20, per_seconds=15 * 60)


def session_response(user_doc, session=None, mfa=False):
    """Profile + short-lived access token. Starts a cookie session unless one is given.

    A new session means a login: remember the device and alert on unknown ones (I-11.05). `mfa=True` (the login's
    second step passed) marks the new session `mfa_at`, which every token of that session then carries (I-13.05)."""
    if session is None:
        from auth.security_alerts import on_login
        on_login(user_doc)
        session = create_session(user_doc)
        if mfa:
            session["mfa_at"] = session["created_at"]
            get_db().sessions.update_one({"_id": session["_id"]}, {"$set": {"mfa_at": session["mfa_at"]}})
    user = User(**user_doc)
    # Last authentication: the login, or a later re-authentication (I-13.06); kept across refreshes.
    authenticated_at = session.get("reauth_at") or session["created_at"]
    auth_time = authenticated_at.replace(tzinfo=datetime.timezone.utc).timestamp()
    user.token = issue_token(user_doc, auth_time=auth_time, session_id=session["_id"], mfa=bool(session.get("mfa_at")))
    return user_json_with_flags(user, user_doc)


def favourite_value_color(user_id):
    """Colour of the user's most important value (highest weight, then their own order), or None without values.
    The generated default avatar (I-05.13) is drawn in it."""
    top = get_db().values.find_one({"user_id": user_id, "archived_at": None}, {"color": 1},
                                   sort=[("weight", -1), ("position", 1), ("_id", 1)])
    return (top or {}).get("color")


def onboarding_json(state):
    """The first-login wizard state as the app sees it (dates as ISO strings), or None before it ever started."""
    if not isinstance(state, dict):
        return None
    return {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in state.items()}


def user_json_with_flags(user, user_doc):
    """User JSON plus `consent_required`: legal documents whose new version the user must
    accept (I-13.10). Every login, refresh, sign-up and profile update carries it, so a
    version bump reaches every signed-in user within one refresh."""
    from auth.consents import outdated_consents
    data = json.loads(user.to_json())
    data["consent_required"] = outdated_consents(user_doc)
    for field in ("gender", "age_range", "location"):   # I-05.19/21: not collected any more; purge pending
        data.pop(field, None)
    data["has_password"] = bool(user_doc.get("password"))   # I-05.09: how to re-authenticate
    data["mfa_enabled"] = mfa.is_enabled(user_doc)            # I-13.04
    # I-11.12: "undeliverable" (bounced) or "unverified_fix" (changed, not confirmed yet) shows the email banner
    data["email_status"] = user_doc.get("email_status") if user_doc.get("email_status") in (
        "undeliverable", "unverified_fix") else None
    data["pending_email"] = user_doc.get("pending_email")   # B-018: waiting for the confirmation link
    data["onboarding"] = onboarding_json(user_doc.get("onboarding"))   # I-04.17: first-login wizard
    data["avatar_color"] = favourite_value_color(user_doc["_id"])          # I-05.13: generated default avatar
    data["avatar_url"] = profile_avatar_url(get_db().profiles.find_one({"_id": user_doc["_id"]}, {"avatar_key": 1}))  # I-05.12
    return json.dumps(data)


# Authenticate using internal users database and return corresponding JWT
@bp.route("/auth/challenge", methods=["GET"])
@rate_limit(30, 60, "challenge")
@returns_json
def bot_challenge():
    """ALTCHA proof-of-work challenge for public forms (plans/11 I-13.08)."""
    return json.dumps(new_challenge())


@bp.route("/auth/login", methods=["POST"])
@rate_limit(10, 60, "login")
@returns_json
@api_doc(security=[{"basicAuth": []}],
         description="Email and password as HTTP Basic credentials. Answers the session (access token + refresh "
                     "cookie), or `{mfa_required, mfa_token}` when two-step verification is on.")
def login():
    credentials = request.authorization
    if not credentials or not credentials.username or credentials.password is None:
        return error(401, "Invalid credentials.", code="INVALID_CREDENTIALS")
    if len(credentials.password) > MAX_LENGTH:   # bounds the work per request (B-023)
        return error(401, "Invalid credentials.", code="INVALID_CREDENTIALS")

    account = normalize_email(credentials.username)
    retry_after = LOGIN_ACCOUNT_THROTTLE.check(account)
    if retry_after:   # same body as the per-IP limit
        security_event("login_throttled", level=logging.WARNING, method="password")
        body, status = error(429, "Too many requests, please try again later.", code="RATE_LIMITED")
        return body, status, {"Retry-After": str(retry_after)}

    user = find_user_by_email(credentials.username)
    hashed = (user or {}).get("password")
    password_ok = verify_password(credentials.password, hashed or _DUMMY_HASH)
    if user is None or not hashed or not password_ok:
        LOGIN_ACCOUNT_THROTTLE.failed(account)
        security_event("login_failed", (user or {}).get("_id"), level=logging.WARNING, method="password",
                       reason="unknown_user" if user is None else ("no_password" if not hashed else "wrong_password"))
        return error(401, "Invalid credentials.", code="INVALID_CREDENTIALS")

    LOGIN_ACCOUNT_THROTTLE.succeeded(account)
    if needs_rehash(hashed):   # B-023: move pre-2026-12-02 hashes to the length-safe format
        get_db().users.update_one({"_id": user["_id"], "password": hashed}, {"$set": {"password": hash_password(credentials.password)}})
    if mfa.is_enabled(user):                   # I-13.04: second step before any session
        return mfa.challenge(user, "password")
    security_event("login_succeeded", user["_id"], method="password")

    track("user_logged_in", {"method": "password"}, user_id=user["_id"], locale=user.get("language"))
    return session_response(user)


@bp.route("/auth/refresh", methods=["POST"])
@rate_limit(30, 60, "refresh")
@returns_json
@api_doc(security=[{"refreshCookie": []}])
def refresh():
    """Rotate the httpOnly refresh cookie and return a fresh access token."""
    try:
        require_same_origin_client()
    except AuthError as exc:
        return error(403, str(exc))
    try:
        user, session = rotate_session()
    except AuthError as exc:
        return error(401, str(exc))
    return session_response(user, session)


# B-029 (ASVS V14.3.1): a logout response tells the browser to drop the API origin's HTTP cache and storage. The
# API has its own origin (api.coresync.me), so this never touches the SPA's settings; the SPA clears its own
# origin in JS (`clearOfflineData`). Cookies are left to `clear_cookie()` so other cookies on the host survive.
LOGOUT_HEADERS = {"Clear-Site-Data": '"cache", "storage"'}


@bp.route("/auth/logout", methods=["POST"])
@returns_json
@api_doc(security=[{"refreshCookie": []}])
def logout():
    """End this browser's session (cookie + its access tokens)."""
    try:
        require_same_origin_client()
    except AuthError as exc:
        return error(403, str(exc))
    revoke_current_session()
    return json.dumps({"message": "Logged out."}), 200, LOGOUT_HEADERS


@bp.route("/auth/logout-all", methods=["POST"])
@returns_json
@api_doc(security=[{"refreshCookie": []}])
def logout_all():
    """End every session of the user on every device. Native apps call it with their bearer token alone: the CSRF
    check is for the cookie flow only (I-15.09)."""
    try:
        if has_refresh_cookie():
            require_same_origin_client()
        user = authenticate()
    except AuthError as exc:
        return error(401, str(exc))
    get_db().users.update_one({"_id": user["_id"]}, {"$inc": {"token_version": 1}})
    revoke_all_sessions(user["_id"])
    revoke_current_session()
    return json.dumps({"message": "Logged out everywhere."}), 200, LOGOUT_HEADERS


# Authenticate using Google OAuth and return corresponding JWT
@bp.route("/auth/google", methods=["POST"])
@rate_limit(10, 60, "google")
@returns_json
def google():
    credential = json_body().get("credential")
    if not isinstance(credential, str) or not credential:
        return error(400, "Google credential is required.", code="GOOGLE_CREDENTIAL_REQUIRED")

    try:
        google_user = id_token.verify_oauth2_token(credential, google_requests.Request(), current_app.config["google_client_id"])
    except ValueError:
        security_event("login_failed", level=logging.WARNING, method="google", reason="invalid_credential")
        return error(401, "Invalid Google credential.", code="INVALID_GOOGLE_CREDENTIAL")

    if not google_user.get("email_verified"):
        return error(401, "Google account email is not verified.", code="GOOGLE_EMAIL_UNVERIFIED")

    user = find_user_by_email(google_user.get("email"))
    if not user:
        return error(404, "User not found. Please sign up first.", "Not Found.", code="USER_NOT_FOUND")

    update = {"$set": {"source": "google", "email_verified": True}}
    if not user.get("email_verified") and user.get("password"):
        # BE-15 account pre-hijacking: Google just proved who owns this email, so a
        # password set by an unverified signup can't be trusted. Revoke it and every
        # session issued with it.
        log.warning("Verified Google login took over unverified account %s; password revoked.", user["_id"])
        update["$set"]["password"] = None
        update["$inc"] = {"token_version": 1}
        revoke_all_sessions(user["_id"])

    get_db().users.update_one({"_id": user["_id"]}, update)
    user = get_db().users.find_one({"_id": user["_id"]})
    if mfa.is_enabled(user):
        return mfa.challenge(user, "google")
    track("user_logged_in", {"method": "google"}, user_id=user["_id"], locale=user.get("language"))
    security_event("login_succeeded", user["_id"], method="google")
    return session_response(get_db().users.find_one({"_id": user["_id"]}))


def _verify_facebook_token(access_token):
    """True if the token is valid *and* was issued to our Facebook app (BE-15)."""
    app_id = current_app.config.get("facebook_app_id")
    app_secret = current_app.config.get("facebook_app_secret")
    response = http_requests.get(
        f"{GRAPH_API}/debug_token",
        params={"input_token": access_token, "access_token": f"{app_id}|{app_secret}"},
        timeout=HTTP_TIMEOUT,
    )
    if response.status_code != 200:
        return False
    data = response.json().get("data") or {}
    return bool(data.get("is_valid")) and str(data.get("app_id")) == str(app_id)


@bp.route("/auth/fb", methods=["POST"])
@rate_limit(10, 60, "facebook")
@returns_json
def fb():
    if not current_app.config.get("facebook_app_id") or not current_app.config.get("facebook_app_secret"):
        return error(503, "Facebook login is not configured.", code="FACEBOOK_UNAVAILABLE")

    access_token = json_body().get("access_token")
    if not isinstance(access_token, str) or not access_token:
        return error(400, "Facebook access token is required.", code="FACEBOOK_TOKEN_REQUIRED")

    try:
        if not _verify_facebook_token(access_token):
            return error(401, "Invalid Facebook token.", code="INVALID_FACEBOOK_TOKEN")
        fb_response = http_requests.get(
            f"{GRAPH_API}/me",
            params={"fields": "email,name", "access_token": access_token},
            timeout=HTTP_TIMEOUT,
        )
    except http_requests.RequestException:
        log.exception("Facebook Graph API unavailable")
        return error(503, "Facebook login is temporarily unavailable.", code="FACEBOOK_UNAVAILABLE")

    if fb_response.status_code != 200:
        return error(401, "Invalid Facebook token.", code="INVALID_FACEBOOK_TOKEN")

    email = fb_response.json().get("email")
    if not email:
        return error(400, "Your Facebook account did not share an email address.", code="FACEBOOK_NO_EMAIL")

    user = find_user_by_email(email)
    if not user:
        return error(404, "User not found. Please sign up first.", "Not Found.", code="USER_NOT_FOUND")

    get_db().users.update_one({"_id": user["_id"]}, {"$set": {"source": "facebook"}})
    if mfa.is_enabled(user):
        return mfa.challenge(user, "facebook")
    track("user_logged_in", {"method": "facebook"}, user_id=user["_id"], locale=user.get("language"))
    return session_response(get_db().users.find_one({"_id": user["_id"]}))
