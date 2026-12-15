"""Indexes for grouped error events (I-12.12)."""
from db.indexes import ERROR_EVENT_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, ERROR_EVENT_INDEXES)


def down(db):
    for collection, _, options in ERROR_EVENT_INDEXES:
        drop_index(db[collection], options["name"])
