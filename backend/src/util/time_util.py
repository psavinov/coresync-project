"""Time conventions (BE-18).

* System timestamps (create/last_modified, notification `expire_at`) are naive
  **UTC** datetimes; that's what PyMongo returns by default.
* User-entered schedule values (action start/end, goal deadline) are naive
  **wall-clock times in the user's timezone**, exactly as the FE sends them.
  "Today" for a user is therefore computed in their timezone.

The user's timezone is taken from the `X-Timezone` request header (IANA name),
then the profile's `timezone` field, then the `default_timezone` setting.
"""
import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import current_app, has_request_context, request

UTC = datetime.timezone.utc


def utcnow():
    return datetime.datetime.now(UTC).replace(tzinfo=None)


def iso_utc(value):
    """A system timestamp (naive UTC, or aware) as ISO 8601 with `Z`, e.g. "2026-11-27T16:52:51.581000Z".

    Use it for instants sent to clients; without the designator browsers read the time as local (B-013).
    Schedule values (wall-clock in the user's timezone) keep their naive form.
    """
    if value is None:
        return None
    if value.tzinfo is not None:
        value = value.astimezone(UTC).replace(tzinfo=None)
    return value.isoformat() + "Z"


def parse_timezone(name):
    if not isinstance(name, str) or not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


def resolve_timezone(user=None):
    candidates = []
    if has_request_context():
        candidates.append(request.headers.get("X-Timezone"))
    candidates.append((user or {}).get("timezone"))
    candidates.append(current_app.config.get("default_timezone", "UTC"))
    for name in candidates:
        tz = parse_timezone(name)
        if tz is not None:
            return tz
    return ZoneInfo("UTC")


def local_now(tz):
    """Current wall-clock time in `tz`, as a naive datetime."""
    return datetime.datetime.now(tz).replace(tzinfo=None)


def local_to_utc(naive_local, tz):
    return naive_local.replace(tzinfo=tz).astimezone(UTC).replace(tzinfo=None)


def end_of_day(naive):
    return naive.replace(hour=23, minute=59, second=59, microsecond=999999)
