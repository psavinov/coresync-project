"""Indexes for dismissed / snoozed insights (I-02.16): unique per (user, code, entity) and a TTL on `until`."""
from db.indexes import INSIGHT_DISMISSAL_INDEXES, create_indexes


def up(db):
    create_indexes(db, INSIGHT_DISMISSAL_INDEXES)


def down(db):
    for collection, _, options in INSIGHT_DISMISSAL_INDEXES:
        db[collection].drop_index(options["name"])
