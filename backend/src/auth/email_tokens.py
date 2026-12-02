"""Single-use tokens for email links (plans/11 I-11.03): verification, password reset, email change
(confirm + cancel, B-018).

Only a SHA-256 hash of the token is stored (`email_tokens._id`), so a database
leak doesn't expose usable links. A token is consumed atomically (deleted on
use), expires by TTL, and creating a new one for the same user + purpose
invalidates the older ones.
"""
import datetime
import hashlib
import secrets

from db.connection import get_db

COLLECTION = "email_tokens"
TTL = {
    "verify_email": datetime.timedelta(hours=24),
    "change_email": datetime.timedelta(hours=24),
    "cancel_email_change": datetime.timedelta(hours=24),   # B-018: link in the notice to the current address
    "reset_password": datetime.timedelta(hours=1),
}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _hash(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_token(user_id, purpose, data=None, db=None):
    """Return the raw token to put in the link (never stored)."""
    if purpose not in TTL:
        raise ValueError(f"Unknown email token purpose {purpose!r}")
    db = db if db is not None else get_db()
    db[COLLECTION].delete_many({"user_id": user_id, "purpose": purpose})
    raw = secrets.token_urlsafe(32)
    now = _now()
    db[COLLECTION].insert_one({
        "_id": _hash(raw), "user_id": user_id, "purpose": purpose, "data": data or {},
        "created_at": now, "expires_at": now + TTL[purpose],
    })
    return raw


def consume_token(raw, purpose, db=None):
    """The token document if valid for `purpose` (and delete it), else None."""
    if not isinstance(raw, str) or not 20 <= len(raw) <= 100:
        return None
    db = db if db is not None else get_db()
    return db[COLLECTION].find_one_and_delete(
        {"_id": _hash(raw), "purpose": purpose, "expires_at": {"$gt": _now()}})


def peek_token(raw, purpose, db=None):
    """The token document if valid for `purpose`, without consuming it."""
    if not isinstance(raw, str) or not 20 <= len(raw) <= 100:
        return None
    db = db if db is not None else get_db()
    return db[COLLECTION].find_one({"_id": _hash(raw), "purpose": purpose, "expires_at": {"$gt": _now()}})


def revoke_tokens(user_id, purpose=None, db=None):
    db = db if db is not None else get_db()
    query = {"user_id": user_id} if purpose is None else {"user_id": user_id, "purpose": purpose}
    db[COLLECTION].delete_many(query)
