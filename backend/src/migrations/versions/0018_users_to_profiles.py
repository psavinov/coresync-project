"""Back-fill `profiles` from `users` (I-05.03, plans/05 §5.7) and the consent trail for existing accounts.

Batched and idempotent: users that already have a profile are skipped, and a consent kind already recorded for a
user isn't recorded again. Existing users' terms/privacy acceptance is recorded with version "legacy" (source
`migration`), so the re-consent modal (I-13.10) asks them to accept the current documents.
"""
import random

from bson import ObjectId

from auth.consents import DEFAULT_VERSIONS
from util.profiles import ensure_profile
from util.time_util import utcnow

BATCH = 500
LEGACY_VERSION = "legacy"
USER_FIELDS = {"name": 1, "location": 1, "date_of_birth": 1, "agreed_with_terms": 1, "subscribed_to_news": 1,
               "create_date": 1}


def _consents(db, user, now):
    recorded = {c["kind"] for c in db.consents.find({"user_id": user["_id"]}, {"kind": 1})}
    wanted = []
    if user.get("agreed_with_terms"):
        wanted += [("terms", LEGACY_VERSION, True), ("privacy", LEGACY_VERSION, True)]
    wanted.append(("marketing", DEFAULT_VERSIONS["marketing"], bool(user.get("subscribed_to_news"))))
    docs = [{"_id": ObjectId(), "user_id": user["_id"], "kind": kind, "version": version, "granted": granted,
             "at": user.get("create_date") or now, "ip_hash": None, "source": "migration"}
            for kind, version, granted in wanted if kind not in recorded]
    if docs:
        db.consents.insert_many(docs)


def up(db, rng=None):
    rng = rng or random.Random()
    now = utcnow()
    last_id = None
    while True:
        query = {"_id": {"$gt": last_id}} if last_id is not None else {}
        batch = list(db.users.find(query, USER_FIELDS).sort("_id", 1).limit(BATCH))
        if not batch:
            break
        for user in batch:
            ensure_profile(db, user, rng, now=user.get("create_date") or now)
            _consents(db, user, now)
        last_id = batch[-1]["_id"]


def down(db):
    """Removes only the back-filled consent records; profiles stay (sign-ups since then own theirs too)."""
    db.consents.delete_many({"source": "migration"})
