"""Server-side product analytics: `track()` and the `events` collection (plans/11 I-14.02).

    from analytics import track
    track("goal_created", user_id=user["_id"], props={"goal_id": gid, "value_id": vid, ...})

* Props are checked against `events.json` (I-14.01): only ids, slugs, counts,
  booleans and enum values, so no personal data can be tracked.
* Without the user's `analytics` consent (I-14.05, `users.analytics_consent`) an
  event has **no actor** at all: it only counts in aggregates. With consent:
* the user id is **never stored**: `actor` is an HMAC of the id with a salt that
  rotates every `ANALYTICS_SALT_ROTATION_DAYS` (default 90). A retired salt is kept
  for an overlap window (`SALT_OVERLAP`, so aggregation jobs can still link a
  user's events across the boundary, I-14.06) and then deleted by a TTL index, after
  which older events can't be tied back to anyone. Anonymous visitors use
  `anonymous_id` (a random client id, I-14.03) instead.
* The document is built in the request (hash, timestamp) and written by the
  `record_analytics_event` job, so requests aren't slowed; without Redis it's
  written inline. Each event has its own `_id`, so a retried job never duplicates it.
* Every call also increments `coresync_domain_events_total{event}` (OB-11): the name only, no props or ids, counted
  with or without consent (docs/privacy/business-metrics.md). Unknown names count as `other`.
* `events` rows expire after 13 months (TTL index on `ts`).
* A schema violation is a programming error: it raises in dev mode and tests,
  and is logged (never raised) in production. Recording never breaks a request.
"""
import datetime
import hashlib
import hmac
import logging
import secrets
import threading
import uuid

from flask import current_app, g, has_app_context, has_request_context

from analytics.events import EventSchemaError, validate_event
from metrics import count as count_metric
from util.time_util import utcnow

log = logging.getLogger(__name__)

EVENTS_COLLECTION = "events"
SALTS_COLLECTION = "analytics_salts"
RETENTION = datetime.timedelta(days=396)        # 13 months
DEFAULT_ROTATION_DAYS = 90
SALT_OVERLAP = datetime.timedelta(days=35)      # covers D30 cohorts that straddle a rotation
EPOCH = datetime.datetime(2026, 1, 1)

_salt_cache = {}
_salt_lock = threading.Lock()


def _rotation_days(config):
    try:
        return max(1, int(config.get("analytics_salt_rotation_days") or DEFAULT_ROTATION_DAYS))
    except (TypeError, ValueError):
        return DEFAULT_ROTATION_DAYS


def salt_period(at, rotation_days):
    """(period id, start, end) of the salt period containing `at`."""
    index = (at - EPOCH).days // rotation_days
    start = EPOCH + datetime.timedelta(days=index * rotation_days)
    return f"p{rotation_days}-{index}", start, start + datetime.timedelta(days=rotation_days)


def current_salt(db, at=None, rotation_days=DEFAULT_ROTATION_DAYS):
    """(salt id, secret) for the period containing `at`, created on first use (race-safe upsert)."""
    period_id, start, end = salt_period(at or utcnow(), rotation_days)
    key = (id(db), period_id)
    cached = _salt_cache.get(key)
    if cached and cached[0] is db:     # identity check: id() of a dropped db can be reused
        return period_id, cached[1]
    with _salt_lock:
        from pymongo import ReturnDocument
        doc = db[SALTS_COLLECTION].find_one_and_update(
            {"_id": period_id},
            {"$setOnInsert": {"secret": secrets.token_hex(32), "valid_from": start, "valid_until": end,
                              "delete_at": end + SALT_OVERLAP}},
            upsert=True, return_document=ReturnDocument.AFTER)
        if len(_salt_cache) > 32:
            _salt_cache.clear()
        _salt_cache[key] = (db, doc["secret"])
        return period_id, doc["secret"]


def actor_for(user_id, secret):
    return "u:" + hmac.new(secret.encode(), str(user_id).encode(), hashlib.sha256).hexdigest()[:32]


def has_analytics_consent(user_id, db):
    user = getattr(g, "current_user", None) if has_request_context() else None
    if not user or user.get("_id") != user_id:
        user = db.users.find_one({"_id": user_id}, {"analytics_consent": 1})
    return bool(user and user.get("analytics_consent"))


def build_event(name, props=None, user_id=None, anonymous_id=None, locale=None, theme=None, db=None, at=None):
    """Validated, pseudonymised `events` document (not yet stored)."""
    from db.connection import get_db
    clean = validate_event(name, props, source=None)
    db = db if db is not None else get_db()
    ts = at or utcnow()
    salt_id = None
    if user_id is not None and not has_analytics_consent(user_id, db):
        user_id = None
    if user_id is not None:
        salt_id, secret = current_salt(db, ts, _rotation_days(current_app.config))
        actor = actor_for(user_id, secret)
    elif anonymous_id:
        actor = "a:" + str(anonymous_id)[:64]
    else:
        actor = None
    user = getattr(g, "current_user", None) if has_request_context() else None
    return {
        "_id": uuid.uuid4().hex,
        "name": name,
        "actor": actor,
        "salt_id": salt_id,
        "props": clean,
        "ts": ts,
        "app_version": current_app.config.get("app_version") or "dev",
        "locale": locale or (user or {}).get("language"),
        "theme": theme,
    }


def store_event(db, event):
    from pymongo.errors import DuplicateKeyError
    try:
        db[EVENTS_COLLECTION].insert_one(dict(event))
    except DuplicateKeyError:   # a retried job already stored it
        pass


def dispatch(events):
    """Store built events: through the `analytics` job queue with Redis, inline otherwise."""
    from dramatiq.brokers.stub import StubBroker
    from jobs import enqueue, runtime
    from jobs.analytics import record_analytics_event
    if isinstance(runtime.broker, StubBroker):
        from db.connection import get_db
        for event in events:
            store_event(get_db(), event)
        return
    for event in events:
        enqueue(record_analytics_event, dict(event, ts=event["ts"].isoformat()))


def track(name, props=None, *, user_id=None, anonymous_id=None, locale=None, theme=None):
    """Record a server-side analytics event. Returns the event id, or None if it wasn't recorded."""
    strict = has_app_context() and (current_app.config.get("dev_mode") or current_app.testing)
    # OB-11: operational total, only the event name; independent of consent and of whether the event is stored.
    count_metric("domain_events_total", event=name)
    try:
        event = build_event(name, props, user_id=user_id, anonymous_id=anonymous_id, locale=locale, theme=theme)
    except EventSchemaError:
        if strict:
            raise
        log.error("Analytics event %s rejected by the schema", name, exc_info=True)
        return None
    except Exception:
        log.warning("Could not build analytics event %s", name, exc_info=True)
        return None
    try:
        dispatch([event])
    except Exception:
        log.warning("Could not record analytics event %s", name, exc_info=True)
        return None
    return event["_id"]
