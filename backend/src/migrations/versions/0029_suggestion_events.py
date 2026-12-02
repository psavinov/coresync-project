"""Suggestion events for ranking (I-03.10): TTL 180 days + per-user lookup."""
from db.indexes import SUGGESTION_EVENT_INDEXES, create_indexes


def up(db):
    create_indexes(db, SUGGESTION_EVENT_INDEXES)


def down(db):
    for collection, _, options in SUGGESTION_EVENT_INDEXES:
        db[collection].drop_index(options["name"])
