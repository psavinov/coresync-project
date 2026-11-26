"""Dismissed / snoozed report insights (I-02.16, plans/02 §2.3): "I know, it's intentional" for SNOOZE_DAYS.

One document per (user, code, entity_id) with `until`; a TTL index removes it afterwards, and reads ignore
expired ones in the meantime, so the insight comes back on its own.
"""
import datetime as dt

from report import rules
from util.time_util import utcnow

COLLECTION = "insight_dismissals"
MAX_DAYS = 365


def dismiss(db, user_id, code, entity_id, until=None, now=None):
    now = now or utcnow()
    until = until or now + dt.timedelta(days=rules.SNOOZE_DAYS)
    until = min(until, now + dt.timedelta(days=MAX_DAYS))
    db[COLLECTION].update_one({"user_id": user_id, "code": code, "entity_id": entity_id},
                              {"$set": {"until": until, "updated_at": now}, "$setOnInsert": {"created_at": now}},
                              upsert=True)
    return until


def restore(db, user_id, code, entity_id):
    return db[COLLECTION].delete_one({"user_id": user_id, "code": code, "entity_id": entity_id}).deleted_count == 1


def active(db, user_id, now=None):
    now = now or utcnow()
    return {(d["code"], d["entity_id"]) for d in db[COLLECTION].find({"user_id": user_id, "until": {"$gt": now}},
                                                                     {"code": 1, "entity_id": 1})}
