"""AI response cache (I-16.01): 24 h TTL and per-user cleanup."""
from db.indexes import AI_CACHE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, AI_CACHE_INDEXES)


def down(db):
    for collection, _, options in AI_CACHE_INDEXES:
        drop_index(db[collection], options["name"])
