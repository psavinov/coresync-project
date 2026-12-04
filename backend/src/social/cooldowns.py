"""Cooldowns and invite expiry (I-06.13, plans/06 §6.1 #6–8).

`start_cooldown(db, a, b, cause)` is the one writer of `cooldowns`: one row per pair, and the latest end wins, so a
short cooldown (a 30-day "Not interested") never cuts a longer one short. Rows go away by themselves: a TTL index on
`until`. While a row is live, `social.rules` answers COOLDOWN for the pair: no suggestion, no invite either way.

    cause        length    started by
    declined     90 days   the recipient declines (I-06.12)
    expired      90 days   an invite nobody answered within 14 days (`expire_invites`, every 15 minutes)
    removed      90 days   a contact is removed (I-06.14)
    unblocked    90 days   a block is lifted (I-06.15)
    dismissed    30 days   "Not interested" on a card (I-06.09)

`expire_invites(db)` turns pending invites past `expires_at` into `expired` (each one atomically, so a last-second
accept and the job can't both win) and starts the pair's cooldown. Nobody is notified: an expired invite simply
shows as expired in the sender's box.
"""
import datetime as dt

from pymongo.errors import DuplicateKeyError

from social import COOLDOWN_DAYS, COOLDOWNS, INVITES
from social.models import Cooldown
from util.time_util import utcnow

DISMISS_DAYS = 30
BATCH = 500


def start_cooldown(db, a, b, cause, now=None, days=COOLDOWN_DAYS):
    """Returns the pair's cooldown end after the call."""
    now = now or utcnow()
    row = Cooldown(users=[a, b], cause=cause, created_at=now, until=now + dt.timedelta(days=days)).to_bson()
    try:
        db[COOLDOWNS].update_one({"pair_key": row["pair_key"]}, {"$setOnInsert": row}, upsert=True)
    except DuplicateKeyError:                                   # a concurrent first write: fall through to the update
        pass
    db[COOLDOWNS].update_one({"pair_key": row["pair_key"], "until": {"$lt": row["until"]}}, {"$set": row})
    return db[COOLDOWNS].find_one({"pair_key": row["pair_key"]}, {"until": 1})["until"]


def expire_invites(db, now=None):
    """pending → expired for invites past their 14 days, plus a cooldown per pair. Returns how many expired."""
    now = now or utcnow()
    count = 0
    for doc in list(db[INVITES].find({"status": "pending", "expires_at": {"$lte": now}},
                                     {"from_user": 1, "to_user": 1}).limit(BATCH)):
        won = db[INVITES].update_one({"_id": doc["_id"], "status": "pending"},
                                     {"$set": {"status": "expired", "responded_at": now}})
        if won.modified_count:
            start_cooldown(db, doc["from_user"], doc["to_user"], "expired", now)
            count += 1
    return count
