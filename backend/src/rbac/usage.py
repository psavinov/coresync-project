"""Usage counters for rate-type limits (I-07.06, plans/07 §7.5): `suggestions.requests_per_day` and the like.

Prefer counting the source data (invites this week, snapshots stored) through `check_limit(usage=…)`. Counters are
for things without a natural record. One document per (user, feature, period):
`{_id: "<user>:<feature>:<period start>", user_id, feature, period_start, count, expires_at}`; the TTL index removes
it 7 days after the period ends.

Periods are calendar periods in UTC: a day starts at 00:00, a week on Monday 00:00, a month on the 1st 00:00.
`consume()` is an atomic check-and-increment (a conditional upsert, so parallel requests can't overshoot).
"""
import datetime

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from rbac.features import spec
from util.time_util import utcnow

COLLECTION = "usage_counters"
KEEP_AFTER_PERIOD = datetime.timedelta(days=7)


def period_bounds(period, now=None):
    """(start, end) of the UTC calendar period containing `now` (naive UTC datetimes)."""
    now = now or utcnow()
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "day":
        return day, day + datetime.timedelta(days=1)
    if period == "week":
        start = day - datetime.timedelta(days=day.weekday())
        return start, start + datetime.timedelta(days=7)
    if period == "month":
        start = day.replace(day=1)
        end = (start + datetime.timedelta(days=32)).replace(day=1)
        return start, end
    raise ValueError(f"Unknown period: {period!r}")


def _period(feature):
    period = spec(feature).get("period")
    if not period:
        raise ValueError(f"{feature} has no period; count its source data instead")
    return period


def _key(user_id, feature, start):
    return f"{user_id}:{feature}:{start:%Y-%m-%d}"


def usage(db, user_id, feature, now=None):
    """Count so far in the current period."""
    start, _ = period_bounds(_period(feature), now)
    doc = db[COLLECTION].find_one({"_id": _key(user_id, feature, start)}, {"count": 1})
    return int(doc["count"]) if doc else 0


def increment(db, user_id, feature, amount=1, now=None):
    """Add `amount` unconditionally (e.g. for an unlimited user); returns the new count."""
    start, end = period_bounds(_period(feature), now)
    doc = db[COLLECTION].find_one_and_update(
        {"_id": _key(user_id, feature, start)},
        {"$inc": {"count": amount},
         "$setOnInsert": {"user_id": user_id, "feature": feature, "period_start": start,
                          "expires_at": end + KEEP_AFTER_PERIOD}},
        upsert=True, return_document=ReturnDocument.AFTER)
    return int(doc["count"])


UPSERT_ATTEMPTS = 3   # a lost creation race retries; a third collision in a row means the quota is full


def consume(db, user_id, feature, limit, amount=1, now=None):
    """Use `amount` of the quota if it fits under `limit` (None = unlimited). Returns (allowed, count, resets_at).

    Atomic: the update only matches while `count <= limit - amount`; when the document exists but is full, the
    upsert's insert collides on `_id` and we report the limit as reached. The same collision also happens when
    parallel first requests of a period race to create the document (B-055): the loser retries, and the document
    now exists, so its update matches unless the quota really is full.
    """
    start, end = period_bounds(_period(feature), now)
    if limit is None:
        return True, increment(db, user_id, feature, amount, now), end
    if amount > limit:
        return False, usage(db, user_id, feature, now), end
    key = _key(user_id, feature, start)
    for attempt in range(UPSERT_ATTEMPTS):
        try:
            doc = db[COLLECTION].find_one_and_update(
                {"_id": key, "count": {"$lte": limit - amount}},
                {"$inc": {"count": amount},
                 "$setOnInsert": {"user_id": user_id, "feature": feature, "period_start": start,
                                  "expires_at": end + KEEP_AFTER_PERIOD}},
                upsert=True, return_document=ReturnDocument.AFTER)
            return True, int(doc["count"]), end
        except DuplicateKeyError:
            # Full, or a parallel request created the document first: full only if it's there and over the limit.
            if db[COLLECTION].count_documents({"_id": key, "count": {"$gt": limit - amount}}, limit=1):
                break
    return False, usage(db, user_id, feature, now), end
