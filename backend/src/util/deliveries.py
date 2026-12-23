"""Delivery records, one per (notification, channel) (I-11.06, plans/11 §11.2).

    ensure(db, nid, "email", user_id)        # idempotent: the second call returns the same record
    rec = begin_attempt(db, nid, "email")    # None → already sent / dead / in flight / backing off: do nothing
    ... send ...
    mark_sent(db, nid, "email", provider_id) or mark_failed(db, nid, "email", "SMTP 451")

Statuses: pending → sending → sent | failed (retried with exponential backoff) → dead after MAX_ATTEMPTS.
`suppressed` is for deliveries skipped on purpose (preferences, bounced address; I-11.07/I-11.10).
A `sending` record whose lease ran out (worker crashed) can be attempted again.
"""
import datetime as dt

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from db.model.base import new_id
from util.time_util import utcnow

COLLECTION = "deliveries"
CHANNELS = ("email", "push", "inbox")
PENDING, SENDING, SENT, FAILED, DEAD, SUPPRESSED = "pending", "sending", "sent", "failed", "dead", "suppressed"
MAX_ATTEMPTS = 5
LEASE = dt.timedelta(minutes=5)
BACKOFF_BASE = dt.timedelta(minutes=1)        # 1, 2, 4, 8 … minutes between attempts


def _key(notification_id, channel):
    if channel not in CHANNELS:
        raise ValueError(f"unknown channel {channel!r}")
    return {"notification_id": notification_id, "channel": channel}


def ensure(db, notification_id, channel, user_id, now=None):
    """(record, created). Creating twice is a no-op thanks to the unique (notification_id, channel) index."""
    now = now or utcnow()
    doc = {"_id": new_id(), **_key(notification_id, channel), "user_id": user_id, "status": PENDING,
           "provider_id": None, "attempts": 0, "last_error": None, "next_attempt_at": None,
           "lease_until": None, "created_at": now, "updated_at": now}
    try:
        db[COLLECTION].insert_one(doc)
        return doc, True
    except DuplicateKeyError:
        return db[COLLECTION].find_one(_key(notification_id, channel)), False


def begin_attempt(db, notification_id, channel, now=None):
    """Atomically take the record for one send attempt, or None when no attempt should happen now."""
    now = now or utcnow()
    retryable = {"$or": [
        {"status": PENDING, "next_attempt_at": None},
        {"status": PENDING, "next_attempt_at": {"$lte": now}},     # deferred (quiet hours)
        {"status": FAILED, "next_attempt_at": {"$lte": now}},
        {"status": SENDING, "lease_until": {"$lt": now}},
    ]}
    return db[COLLECTION].find_one_and_update(
        {**_key(notification_id, channel), **retryable},
        {"$set": {"status": SENDING, "lease_until": now + LEASE, "updated_at": now}, "$inc": {"attempts": 1}},
        return_document=ReturnDocument.AFTER)


def mark_sent(db, notification_id, channel, provider_id=None, now=None):
    now = now or utcnow()
    return db[COLLECTION].find_one_and_update(
        _key(notification_id, channel),
        {"$set": {"status": SENT, "provider_id": provider_id, "lease_until": None, "last_error": None,
                  "sent_at": now, "updated_at": now}},
        return_document=ReturnDocument.AFTER)


def mark_failed(db, notification_id, channel, error, now=None):
    """Schedule a retry with backoff, or dead-letter after MAX_ATTEMPTS."""
    now = now or utcnow()
    rec = db[COLLECTION].find_one(_key(notification_id, channel))
    if rec is None:
        return None
    attempts = rec.get("attempts", 0)
    update = {"last_error": str(error)[:500], "lease_until": None, "updated_at": now}
    if attempts >= MAX_ATTEMPTS:
        update.update(status=DEAD, next_attempt_at=None)
    else:
        update.update(status=FAILED, next_attempt_at=now + BACKOFF_BASE * 2 ** max(attempts - 1, 0))
    return db[COLLECTION].find_one_and_update(_key(notification_id, channel), {"$set": update},
                                              return_document=ReturnDocument.AFTER)


def mark_suppressed(db, notification_id, channel, reason, now=None, attempted=False):
    """Never send it. `attempted`: called by the send attempt that holds the record (nobody left to send to)."""
    now = now or utcnow()
    states = [PENDING, FAILED, SENDING] if attempted else [PENDING, FAILED]
    return db[COLLECTION].find_one_and_update(
        {**_key(notification_id, channel), "status": {"$in": states}},
        {"$set": {"status": SUPPRESSED, "last_error": reason, "next_attempt_at": None, "updated_at": now}},
        return_document=ReturnDocument.AFTER)


def defer(db, notification_id, channel, until, reason, now=None):
    """Keep a pending delivery for later (quiet hours, digests). `begin_attempt` ignores it until `until`."""
    now = now or utcnow()
    return db[COLLECTION].find_one_and_update(
        {**_key(notification_id, channel), "status": {"$in": [PENDING, FAILED]}},
        {"$set": {"status": PENDING, "next_attempt_at": until, "last_error": reason, "updated_at": now}},
        return_document=ReturnDocument.AFTER)


def due_retries(db, now=None, limit=200):
    """(notification_id, channel) pairs whose next attempt is due: failed retries and deferred deliveries."""
    now = now or utcnow()
    query = {"status": {"$in": [FAILED, PENDING]}, "next_attempt_at": {"$lte": now}, "digest": {"$exists": False}}
    return [(d["notification_id"], d["channel"]) for d in db[COLLECTION].find(query, {"notification_id": 1, "channel": 1})
            .sort("next_attempt_at", 1).limit(limit)]
