"""Indexes for archived values, goals and actions (I-04.05). `archived_at` is optional: nothing to backfill."""
from db.indexes import ARCHIVE_INDEXES, create_indexes


def up(db):
    create_indexes(db, ARCHIVE_INDEXES)


def down(db):
    for collection, _, options in ARCHIVE_INDEXES:
        db[collection].drop_index(options["name"])
