"""Indexes for grouped error events (I-12.12)."""
from db.indexes import ERROR_EVENT_INDEXES, create_indexes


def up(db):
    create_indexes(db, ERROR_EVENT_INDEXES)


def down(db):
    for collection, _, options in ERROR_EVENT_INDEXES:
        db[collection].drop_index(options["name"])
