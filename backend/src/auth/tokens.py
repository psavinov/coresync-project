"""JWT issuing and verification in one place (BE-12, BE-15).

Key rotation (I-13.18): tokens carry `kid` (a fingerprint of the signing secret, never the secret). They're signed
with SECRET_KEY and verified with SECRET_KEY or, while rotating, SECRET_KEY_PREVIOUS, so nobody is logged out:
old tokens keep working until they expire (15 min) — see docs/runbooks/secret-rotation.md.

Tokens carry `ver` = the user's `token_version`; bumping it revokes every
outstanding token for that user (verified Google takeover, logout).
`auth_time` is the original login time and survives refreshes, so a session
can't be extended past `session_max_age_hours` (BE-16).
"""
import datetime
import hashlib

import jwt
from flask import current_app, request

from db.connection import get_db

ISSUER = "VGF"
DEFAULT_ACCESS_TOKEN_MINUTES = 15
ALGORITHM = "HS256"


class AuthError(Exception):
    """Authentication failed; the message is safe to show to the client."""


def key_id(secret):
    return hashlib.sha256(f"kid:{secret}".encode()).hexdigest()[:12]


def signing_keys():
    """[(kid, secret)]: the current key first, then the previous one when set."""
    keys = [current_app.config["secret_key"]]
    previous = current_app.config.get("secret_key_previous")
    if previous and previous != keys[0]:
        keys.append(previous)
    return [(key_id(k), k) for k in keys]


def _verification_keys(token):
    kid = jwt.get_unverified_header(token).get("kid")
    keys = signing_keys()
    if kid is None:                    # issued before I-13.18: try every key
        return [k for _, k in keys]
    return [k for key_kid, k in keys if key_kid == kid]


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
    kid, secret = signing_keys()[0]
    return jwt.encode(payload, secret, ALGORITHM, headers={"kid": kid})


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
    claims = None
    try:
        for secret in _verification_keys(token):
            try:
                claims = jwt.decode(token, secret, algorithms=[ALGORITHM],
                                    issuer=ISSUER, options={"require": ["exp", "sub", "iss"]})
                break
            except jwt.InvalidSignatureError:
                continue
    except jwt.InvalidTokenError:
        raise AuthError("Invalid or expired authentication token.")
    if claims is None:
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
