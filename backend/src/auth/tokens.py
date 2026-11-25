"""JWT issuing and verification in one place (BE-12, BE-15).

Tokens carry `ver` = the user's `token_version`; bumping it revokes every
outstanding token for that user (verified Google takeover, logout).
`auth_time` is the original login time and survives refreshes, so a session
can't be extended past `session_max_age_hours` (BE-16).
"""
import datetime

import jwt
from flask import current_app, request

from db.connection import get_db

ISSUER = "VGF"
DEFAULT_ACCESS_TOKEN_MINUTES = 15
ALGORITHM = "HS256"


class AuthError(Exception):
    """Authentication failed; the message is safe to show to the client."""


def access_token_ttl():
    return datetime.timedelta(minutes=float(current_app.config.get("access_token_minutes", DEFAULT_ACCESS_TOKEN_MINUTES)))


def issue_token(user_doc, auth_time=None, session_id=None):
    """Short-lived access token. `sid` ties it to a refresh session so logout revokes it at once."""
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "iss": ISSUER,
        "sub": user_doc["_id"],
        "iat": now,
        "exp": now + access_token_ttl(),
        "auth_time": int(auth_time if auth_time is not None else now.timestamp()),
        "ver": user_doc.get("token_version", 0),
    }
    if session_id:
        payload["sid"] = session_id
    return jwt.encode(payload, current_app.config["secret_key"], ALGORITHM)


def bearer_token():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def authenticate(with_claims=False):
    """Return the user document (and claims) for the request's bearer token or raise AuthError."""
    token = bearer_token()
    if not token:
        raise AuthError("Authentication token is missing.")
    try:
        claims = jwt.decode(token, current_app.config["secret_key"], algorithms=[ALGORITHM],
                            issuer=ISSUER, options={"require": ["exp", "sub", "iss"]})
    except jwt.InvalidTokenError:
        raise AuthError("Invalid or expired authentication token.")

    user = get_db().users.find_one({"_id": claims["sub"]})
    if user is None:
        raise AuthError("Invalid authentication token.")
    if claims.get("ver", 0) != user.get("token_version", 0):
        raise AuthError("Session has been revoked, please log in again.")
    if "sid" in claims:
        from auth.sessions import session_is_active  # avoid import cycle
        if not session_is_active(claims["sid"], user["_id"]):
            raise AuthError("Session has ended, please log in again.")
    return (user, claims) if with_claims else user
