"""Delivery router (I-11.07, plans/11 §11.1–11.2): which channels, besides the in-app inbox, a notification uses.

`decide()` is a pure function over the notification, the user's preferences, their email state, presence and the
local time; it returns one decision per channel:

    send               deliver now
    digest:<daily|weekly>   leave for the digest job (I-11.08)
    defer              quiet hours: try again when they end (security alerts ignore quiet hours)
    skip:<reason>      off | seen | no_device | undeliverable | opted_out | rate_capped | transactional
                       (security alerts are emailed directly by the auth flow, so the router never emails them)

`route()` applies the decisions through idempotent `deliveries` records (retries with backoff, dead-letter after
`deliveries.MAX_ATTEMPTS`). A job (jobs/delivery.py) routes inbox notifications once they're PRESENCE_WINDOW old,
so a notification the user already read in the app sends nothing else.
"""
import datetime as dt
import logging

from email_delivery import bounces, unsubscribe
from notifications import preferences, repository
from util import deliveries
from util.time_util import UTC, parse_timezone, utcnow
from web_push import service as web_push

log = logging.getLogger(__name__)

PRESENCE_WINDOW = dt.timedelta(minutes=2)
PUSH_PER_MINUTE = 1
EMAIL_CATEGORY = {"security.alert": "security", "reminder.due": "reminders", "system.notice": "marketing"}
CHANNELS = ("email", "push")


def email_category(type_):
    return EMAIL_CATEGORY.get(type_, "digest")


def _quiet_end(prefs, local_now):
    end = dt.time.fromisoformat(prefs["quiet_hours"]["end"])
    candidate = dt.datetime.combine(local_now.date(), end, tzinfo=local_now.tzinfo)
    return candidate if candidate > local_now else candidate + dt.timedelta(days=1)


def decide(notification, prefs, user, local_now, seen=False, has_push_device=False, recent_pushes=0):
    """{channel: decision} for email and push (see module docstring). `local_now` is aware, in the user's zone."""
    type_ = notification["type"]
    security = type_ == "security.alert"
    quiet = not security and preferences.in_quiet_hours(prefs, local_now.time())
    out = {}

    mode = "instant" if security else prefs["types"][type_]["email"]
    if security:                       # the auth flow already sent its transactional email (always, unconditionally)
        out["email"] = "skip:transactional"
    elif mode == "off":
        out["email"] = "skip:off"
    elif bounces.is_undeliverable(user):
        out["email"] = "skip:undeliverable"
    elif not unsubscribe.wants(user, email_category(type_)):
        out["email"] = "skip:opted_out"
    elif seen and not security:
        out["email"] = "skip:seen"
    elif mode in ("daily", "weekly"):
        out["email"] = f"digest:{mode}"
    else:
        out["email"] = "defer" if quiet else "send"

    if not preferences.allows(prefs, type_, "push"):
        out["push"] = "skip:off"
    elif not has_push_device:
        out["push"] = "skip:no_device"
    elif seen:
        out["push"] = "skip:seen"
    elif quiet:
        out["push"] = "defer"
    elif recent_pushes >= PUSH_PER_MINUTE:
        out["push"] = "skip:rate_capped"
    else:
        out["push"] = "send"
    return out


def _seen(notification, now):
    read_at = notification.get("read_at")
    return bool(read_at and read_at - notification["created_at"] <= PRESENCE_WINDOW)


def _send_email(db, notification, user):
    from email_delivery.sender import get_email_sender
    from auth.verification import app_link
    params = {"name": user.get("name") or "", "summary": notification["i18n"]["params"].get("summary", ""),
              "link": app_link("/app"), "settings_link": app_link("/settings/notifications")}
    category = email_category(notification["type"])
    return get_email_sender().send(
        notification["type"].replace(".", "_"), user["email"], user.get("language") or "en", params,
        category=category, headers=unsubscribe.headers(user["_id"], category),
        return_path=bounces.verp_address(user["_id"]))


def _send_push(db, notification, user):
    # I-11.15: browsers; the native apps' FCM/APNs senders join it here
    return f"web:{web_push.send(db, notification, user)}"


SENDERS = {"email": _send_email, "push": _send_push}


def route(db, notification_id, now=None):
    """Apply the router to one stored notification. Returns {channel: decision}. Safe to call repeatedly."""
    now = now or utcnow()
    notification = db[repository.COLLECTION].find_one({"_id": notification_id})
    if notification is None:
        return {}
    user = db.users.find_one({"_id": notification["user_id"]}) or {}
    prefs = preferences.get(db, notification["user_id"])
    tz = parse_timezone(user.get("timezone")) or parse_timezone("UTC")
    local_now = now.replace(tzinfo=UTC).astimezone(tz)
    pushes = db.deliveries.count_documents({"user_id": notification["user_id"], "channel": "push", "status": "sent",
                                            "sent_at": {"$gte": now - dt.timedelta(minutes=1)}})
    decisions = decide(notification, prefs, user, local_now, seen=_seen(notification, now),
                       has_push_device=web_push.has_subscription(db, notification["user_id"]), recent_pushes=pushes)
    for channel, decision in decisions.items():
        record, _ = deliveries.ensure(db, notification_id, channel, notification["user_id"], now)
        if record["status"] in (deliveries.SENT, deliveries.DEAD, deliveries.SUPPRESSED):
            continue                                       # already decided earlier: idempotent
        if decision.startswith("skip:"):
            deliveries.mark_suppressed(db, notification_id, channel, decision[5:], now)
        elif decision.startswith("digest:"):
            db.deliveries.update_one({"_id": record["_id"]}, {"$set": {"digest": decision[7:], "updated_at": now}})
        elif decision == "defer":
            until = _quiet_end(prefs, local_now).astimezone(UTC).replace(tzinfo=None)
            deliveries.defer(db, notification_id, channel, until, "quiet_hours", now)
        else:
            attempt(db, notification, user, channel, now)
    return decisions


def attempt(db, notification, user, channel, now=None):
    """One send attempt for a delivery (if it's due); failures are retried with backoff."""
    now = now or utcnow()
    if deliveries.begin_attempt(db, notification["_id"], channel, now) is None:
        return None
    sender = SENDERS.get(channel)
    if sender is None:
        return deliveries.mark_suppressed(db, notification["_id"], channel, "no_sender", now, attempted=True)
    try:
        provider_id = sender(db, notification, user)
    except web_push.NoSubscription:                               # every browser unsubscribed meanwhile
        return deliveries.mark_suppressed(db, notification["_id"], channel, "no_device", now, attempted=True)
    except Exception as exc:                               # SMTP down, bad address…: retry later
        log.warning("delivery of a %s notification by %s failed: %s", notification["type"], channel, exc)
        return deliveries.mark_failed(db, notification["_id"], channel, exc, now)
    repository.mark_delivered(db, notification["_id"], channel, now)
    return deliveries.mark_sent(db, notification["_id"], channel, provider_id, now)


def run(db, now=None, limit=500):
    """Route notifications older than the presence window that weren't routed yet, then due retries."""
    now = now or utcnow()
    counts = {"routed": 0, "retried": 0}
    cutoff = now - PRESENCE_WINDOW
    for doc in db[repository.COLLECTION].find({"routed_at": None, "created_at": {"$lte": cutoff}}, {"_id": 1}).limit(limit):
        if db[repository.COLLECTION].update_one({"_id": doc["_id"], "routed_at": None},
                                                {"$set": {"routed_at": now}}).modified_count:
            route(db, doc["_id"], now)
            counts["routed"] += 1
    for notification_id, channel in deliveries.due_retries(db, now):
        notification = db[repository.COLLECTION].find_one({"_id": notification_id})
        if notification:
            attempt(db, notification, db.users.find_one({"_id": notification["user_id"]}) or {}, channel, now)
            counts["retried"] += 1
    return counts
