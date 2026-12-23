"""Google ID-token verification with a bounded wait (BR-02), and the account binding (SF-046).

`google.auth.transport.requests.Request()` fetches Google's signing keys with a 120-second default timeout and a new
connection each time. Sign-in, sign-up and re-authentication with Google use `verify_google_id_token` instead: one
shared session (keep-alive) and a 5-second timeout, so a slow Google answer fails the request quickly with the
usual "invalid Google credential" error instead of holding a worker.

SF-046 (ASVS V10.5.2): an account is bound to the Google account that first signed in to it by Google's `sub` (stable,
never reused), not only by the email address, which can pass to someone else (a Workspace address re-issued, a lapsed
domain registered again). `bind_google_account` stores `users.google_sub` on first use and afterwards accepts only the
same `sub`. Proving the address another way (password reset link, confirmed email change) clears the binding, so the
owner of the address can link another Google account; that is the same trust the account's recovery already gives
the address.
"""
import hmac

from pymongo.errors import DuplicateKeyError
import requests
from google.auth.exceptions import TransportError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

TIMEOUT_SECONDS = 5


class _BoundedRequest(google_requests.Request):
    def __call__(self, url, method="GET", body=None, headers=None, timeout=None, **kwargs):
        return super().__call__(url, method=method, body=body, headers=headers,
                                timeout=min(timeout or TIMEOUT_SECONDS, TIMEOUT_SECONDS), **kwargs)


_REQUEST = _BoundedRequest(session=requests.Session())


def verify_google_id_token(credential, client_id):
    """`id_token.verify_oauth2_token` with the bounded transport. Raises ValueError for a bad token and also when
    Google's keys can't be fetched in time, so callers answer with their usual error instead of a 500.
    Without a configured client ID every token is refused: the library skips the audience check for None."""
    if not client_id:
        raise ValueError("GOOGLE_CLIENT_ID is not configured")
    try:
        info = id_token.verify_oauth2_token(credential, _REQUEST, client_id)
    except TransportError as exc:
        raise ValueError(f"Google keys unavailable: {type(exc).__name__}") from exc
    if not isinstance(info.get("sub"), str) or not info["sub"]:      # SF-046: the account binding needs it
        raise ValueError("Google ID token without a subject")
    return info


def bind_google_account(db, user, info):
    """True when the Google account in `info` may act for `user` (SF-046): the one already bound, or none yet, in which
    case it is bound now. False for another Google account, or one already bound to a different user."""
    sub = info["sub"]
    stored = user.get("google_sub")
    if stored:
        return hmac.compare_digest(str(stored), sub)
    try:
        result = db.users.update_one({"_id": user["_id"], "google_sub": {"$exists": False}}, {"$set": {"google_sub": sub}})
    except DuplicateKeyError:
        return False
    if result.modified_count:
        user["google_sub"] = sub
        return True
    current = (db.users.find_one({"_id": user["_id"]}, {"google_sub": 1}) or {}).get("google_sub")   # a parallel bind
    return bool(current) and hmac.compare_digest(str(current), sub)


def unbind_google_account(db, user_id):
    """The address was proven another way (reset link, confirmed email change): the next Google sign-in binds anew."""
    db.users.update_one({"_id": user_id}, {"$unset": {"google_sub": ""}})
