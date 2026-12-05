"""24 h response cache (I-16.01, plans/16 §16.3): the same input gives the same output for a day.

`ai_cache` documents: `{_id: sha256 key, user_id, use_case, result, created_at, expires_at}` with a TTL index on
`expires_at`. The key covers the user, use case, language, provider, template version and the whole context, so any
change in the data, the template or the back-end is a miss. `user_id` is kept so account deletion removes the rows
(`util/account_deletion.OWNED_BY_USER_ID`), and the data export includes them like other owned data.
"""
import datetime as dt
import hashlib
import json

from util.time_util import utcnow

COLLECTION = "ai_cache"
TTL = dt.timedelta(hours=24)


def key(user_id, use_case, language, provider, template_version, context_data):
    payload = json.dumps([str(user_id), use_case, language, provider, template_version, context_data],
                         sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get(db, cache_key, now=None):
    doc = db[COLLECTION].find_one({"_id": cache_key, "expires_at": {"$gt": now or utcnow()}})
    return doc["result"] if doc else None


def put(db, cache_key, user_id, use_case, result, now=None):
    now = now or utcnow()
    db[COLLECTION].replace_one({"_id": cache_key}, {"_id": cache_key, "user_id": user_id, "use_case": use_case,
                                                    "result": result, "created_at": now, "expires_at": now + TTL},
                               upsert=True)


def drop_user(db, user_id):
    db[COLLECTION].delete_many({"user_id": user_id})
