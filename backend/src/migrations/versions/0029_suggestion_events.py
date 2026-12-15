"""Suggestion events for ranking (I-03.10): TTL 180 days + per-user lookup."""
from db.indexes import SUGGESTION_EVENT_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, SUGGESTION_EVENT_INDEXES)


def down(db):
    for collection, _, options in SUGGESTION_EVENT_INDEXES:
        drop_index(db[collection], options["name"])
