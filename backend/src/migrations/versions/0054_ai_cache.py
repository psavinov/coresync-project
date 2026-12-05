"""AI response cache (I-16.01): 24 h TTL and per-user cleanup."""
from db.indexes import AI_CACHE_INDEXES, create_indexes


def up(db):
    create_indexes(db, AI_CACHE_INDEXES)


def down(db):
    for collection, _, options in AI_CACHE_INDEXES:
        db[collection].drop_index(options["name"])
