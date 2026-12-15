"""Matching job (I-06.08): index for profiles whose match list is due."""
from db.indexes import MATCHING_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, MATCHING_INDEXES)


def down(db):
    for collection, _, options in MATCHING_INDEXES:
        drop_index(db[collection], options["name"])
