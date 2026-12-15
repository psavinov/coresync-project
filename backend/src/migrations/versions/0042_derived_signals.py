"""Derived profile signals (I-05.20): index for the debounced recompute job."""
from db.indexes import DERIVED_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, DERIVED_INDEXES)


def down(db):
    for collection, _, options in DERIVED_INDEXES:
        drop_index(db[collection], options["name"])
