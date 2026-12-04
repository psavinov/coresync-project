"""Matching job (I-06.08): index for profiles whose match list is due."""
from db.indexes import MATCHING_INDEXES, create_indexes


def up(db):
    create_indexes(db, MATCHING_INDEXES)


def down(db):
    for collection, _, options in MATCHING_INDEXES:
        db[collection].drop_index(options["name"])
