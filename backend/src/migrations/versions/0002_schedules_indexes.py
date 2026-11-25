"""Indexes for per-user schedules (I-12.09)."""
from db.indexes import SCHEDULE_INDEXES, create_indexes


def up(db):
    create_indexes(db, SCHEDULE_INDEXES)


def down(db):
    for collection, _, options in SCHEDULE_INDEXES:
        db[collection].drop_index(options["name"])
