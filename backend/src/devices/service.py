"""Device registry (I-15.10, plans/15 §15.2): one document per push token.

`devices {_id, user_id, platform: ios|android|web, token, keys?, vapid_key?, app_version, locale, session_id,
created_at, last_seen_at}`. `web` (I-11.15) is a browser's Web Push subscription: `token` is its endpoint, see
web_push/service.py.

* Registering the same token again updates it (and moves it to the signed-in user: a phone that changes hands or
  accounts must not keep getting the previous user's pushes).
* `session_id` is the refresh session that registered it (`sid` of the access token). When that session ends
  (logout, token revoke, reuse detection, logout everywhere) its devices are removed, so a signed-out phone gets no
  pushes. Browsers get Web Push; the native apps' sender (FCM/APNs) isn't built yet.
* At most `MAX_PER_USER` devices; the least recently seen ones are dropped.
* Erased with the account; the data export leaves out `token` and `keys`.
"""
from pymongo import ReturnDocument

from db.model.base import new_id
from util.time_util import utcnow

COLLECTION = "devices"
WEB = "web"
MAX_PER_USER = 20
PUBLIC_FIELDS = ("_id", "platform", "app_version", "locale", "created_at", "last_seen_at")


def public(doc, current_session=None):
    data = {k: doc.get(k) for k in PUBLIC_FIELDS}
    data["this_session"] = bool(current_session and doc.get("session_id") == current_session)
    return data


def register(db, user_id, session_id, platform, token, app_version=None, locale=None, keys=None,
             vapid_key=None):
    now = utcnow()
    doc = db[COLLECTION].find_one_and_update(
        {"token": token},
        {"$set": {"user_id": user_id, "platform": platform, "app_version": app_version, "locale": locale,
                  "session_id": session_id, "last_seen_at": now, **({"keys": keys, "vapid_key": vapid_key} if keys else {})},
         "$setOnInsert": {"_id": new_id(), "created_at": now}},
        upsert=True, return_document=ReturnDocument.AFTER)
    extra = list(db[COLLECTION].find({"user_id": user_id}, {"_id": 1}).sort("last_seen_at", -1).skip(MAX_PER_USER))
    if extra:
        db[COLLECTION].delete_many({"_id": {"$in": [d["_id"] for d in extra]}})
    return doc


def drop_sessions(db, session_ids):
    """Devices registered by sessions that just ended."""
    ids = [s for s in session_ids if s]
    if ids:
        db[COLLECTION].delete_many({"session_id": {"$in": ids}})


def drop_user(db, user_id):
    db[COLLECTION].delete_many({"user_id": user_id})
