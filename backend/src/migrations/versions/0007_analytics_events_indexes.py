"""Indexes for analytics events and salts (I-14.02)."""
from db.indexes import ANALYTICS_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, ANALYTICS_INDEXES)


def down(db):
    for collection, _, options in ANALYTICS_INDEXES:
        drop_index(db[collection], options["name"])
