"""Indexes for per-user schedules (I-12.09)."""
from db.indexes import SCHEDULE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, SCHEDULE_INDEXES)


def down(db):
    for collection, _, options in SCHEDULE_INDEXES:
        drop_index(db[collection], options["name"])
