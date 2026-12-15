"""`notify()` (I-08.03, plans/08 §8.3.3): the one function producers call.

    notify(user_id, "reminder.due", "REMINDER_DUE", {"summary": "Call mom"}, data={"action_id": "a1"},
           priority="high", dedupe_key="reminder:a1:2026-11-25")

It stores the notification (a repeated dedupe key is a no-op and returns None) and publishes a
`notification.created` frame on `user:<id>`; the events process (I-08.08/09) turns frames into SSE. Producers
never touch SSE code. `publish_control()` sends control events (`notification.read`, `session.revoked`, …) to the
user's open streams. Publishing is best-effort: a pub/sub outage never fails the producer.
"""
import logging
import time

from db.connection import get_db
from notifications import repository
from notifications.model import InboxNotification
from util.pubsub import get_pubsub
from util.time_util import iso_utc

log = logging.getLogger(__name__)

# chat.message / chat.read (I-06.26): "go fetch" pings for an open chat; ids only, the REST API stays the source of truth.
CONTROL_EVENTS = ("notification.read", "notification.read_all", "notification.cleared", "session.revoked",
                  "session.reauth", "chat.message", "chat.read")


def channel(user_id):
    return f"user:{user_id}"


def public(doc):
    """What clients see of a notification (no user id, no dedupe key)."""
    return {"id": doc["_id"], "type": doc["type"], "i18n": doc["i18n"], "data": doc.get("data") or {},
            "priority": doc.get("priority", "normal"), "created_at": iso_utc(doc["created_at"]),
            "read_at": iso_utc(doc.get("read_at"))}


def _publish(user_id, message):
    message = {**message, "published_at": time.time()}     # I-08.20: delivery latency on the events side
    try:
        get_pubsub().publish(channel(user_id), message)
        return True
    except Exception:          # Redis down: the inbox still has it; clients catch up via replay / unread-count
        from metrics import count
        count("redis_errors_total", component="pubsub")          # OB-05
        log.warning("could not publish %s for a user", message.get("event"), exc_info=True)
        return False


def notify(user_id, type, code, params=None, data=None, priority="normal", dedupe_key=None, db=None):
    db = db if db is not None else get_db()
    notification = InboxNotification(user_id=user_id, type=type, i18n={"code": code, "params": params or {}},
                                     data=data or {}, priority=priority, dedupe_key=dedupe_key)
    doc = repository.insert(db, notification)
    if doc is None:
        return None
    from metrics import count
    count("notifications_created_total", kind=type)            # OB-06: the closed list is notifications.model.TYPES
    _publish(user_id, {"event": "notification.created", "id": doc["_id"], "data": public(doc)})
    return doc


def publish_control(user_id, event, data=None):
    if event not in CONTROL_EVENTS:
        raise ValueError(f"unknown control event {event!r}")
    return _publish(user_id, {"event": event, "data": data or {}})
