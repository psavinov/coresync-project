"""Change log of the user's own edits (I-02.23, plans/02 §2.7 traceability): one `entity_changes` entry per changed
field, kept for a year (TTL). It lets the report explain score changes ("you raised Health's importance on May 3").
Only the user's own planning data is logged — never credentials or other people's data."""
from util.time_util import utcnow

COLLECTION = "entity_changes"
IGNORED_FIELDS = {"last_modified_date", "updated_at", "_id", "user_id"}


def record_changes(db, user_id, entity_type, entity_id, before, update, at=None):
    """Log each field of `update` whose value differs from `before`. Returns the number of entries written."""
    at = at or utcnow()
    entries = [
        {"user_id": user_id, "entity_type": entity_type, "entity_id": entity_id, "field": field,
         "old": (before or {}).get(field), "new": new, "at": at}
        for field, new in update.items()
        if field not in IGNORED_FIELDS and (before or {}).get(field) != new
    ]
    if entries:
        db[COLLECTION].insert_many(entries)
    return len(entries)


def record_lifecycle(db, user_id, entity_type, entity_id, event, at=None):
    """Deletes, archives and restores: `field` is the event name (deleted | archived | restored)."""
    db[COLLECTION].insert_one({"user_id": user_id, "entity_type": entity_type, "entity_id": entity_id,
                               "field": event, "old": None, "new": None, "at": at or utcnow()})


def history(db, user_id, entity_type=None, entity_id=None):
    query = {"user_id": user_id}
    if entity_type:
        query["entity_type"] = entity_type
    if entity_id:
        query["entity_id"] = entity_id
    return list(db[COLLECTION].find(query, {"_id": 0}).sort("at", 1))
