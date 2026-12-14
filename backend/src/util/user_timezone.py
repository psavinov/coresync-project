"""B-090: the account follows the browser's time zone.

The SPA (and the apps) send the device's IANA zone in `X-Timezone` with every request. Request handlers already use
it (`time_util.resolve_timezone`), but reminders and background jobs only know the zone saved on the account, which
nothing wrote, so they used the server default. On any authenticated request whose header names a valid zone that
differs from the saved one, save it and move the user's reminders to it.
"""
import logging

from flask import has_request_context, request

from util.time_util import parse_timezone

log = logging.getLogger(__name__)


def remember_timezone(user):
    """Save the request's `X-Timezone` on `user` when it is valid and new. Returns the zone name saved, or None."""
    if not has_request_context() or not user:
        return None
    name = request.headers.get("X-Timezone")
    tz = parse_timezone(name)
    if tz is None or tz.key == user.get("timezone"):
        return None
    from db.connection import get_db
    from util import reminder_schedule
    db = get_db()
    db.users.update_one({"_id": user["_id"]}, {"$set": {"timezone": tz.key}})
    user["timezone"] = tz.key
    try:
        reminder_schedule.resync_user(db, user["_id"], tz)
    except Exception:   # never fail the request over it; the next request retries
        log.exception("reminder resync after a time zone change failed for user %s", user["_id"])
        db.users.update_one({"_id": user["_id"]}, {"$unset": {"timezone": ""}})
        return None
    return tz.key
