"""Feature flags (I-14.08): `flags` (keyed by flag key) and `flag_settings` (the cache version). No extra indexes."""
from db.indexes import FLAG_COLLECTIONS


def up(db):
    existing = set(db.list_collection_names())
    for name in FLAG_COLLECTIONS:
        if name not in existing:
            db.create_collection(name)
    db.flag_settings.update_one({"_id": "global"}, {"$setOnInsert": {"version": 0}}, upsert=True)


def down(db):
    """Flags are operational data: leave them."""
