"""Indexes for the change log (I-02.23): per-entity history and a 1-year TTL on `at`."""
from db.indexes import CHANGE_LOG_INDEXES, create_indexes


def up(db):
    create_indexes(db, CHANGE_LOG_INDEXES)


def down(db):
    for collection, _, options in CHANGE_LOG_INDEXES:
        db[collection].drop_index(options["name"])
