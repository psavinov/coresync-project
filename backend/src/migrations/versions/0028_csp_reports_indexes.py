"""Indexes for grouped CSP violation reports (I-13.03)."""
from db.indexes import CSP_REPORT_INDEXES, create_indexes


def up(db):
    create_indexes(db, CSP_REPORT_INDEXES)


def down(db):
    for collection, _, options in CSP_REPORT_INDEXES:
        db[collection].drop_index(options["name"])
