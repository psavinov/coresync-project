"""Indexes for archived values, goals and actions (I-04.05). `archived_at` is optional: nothing to backfill."""
from db.indexes import ARCHIVE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, ARCHIVE_INDEXES)


def down(db):
    for collection, _, options in ARCHIVE_INDEXES:
        drop_index(db[collection], options["name"])
