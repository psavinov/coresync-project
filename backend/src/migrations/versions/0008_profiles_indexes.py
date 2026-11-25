"""Unique case-insensitive handle index on profiles (I-05.01)."""
from db.indexes import PROFILE_INDEXES, create_indexes


def up(db):
    create_indexes(db, PROFILE_INDEXES)


def down(db):
    for collection, _, options in PROFILE_INDEXES:
        db[collection].drop_index(options["name"])
