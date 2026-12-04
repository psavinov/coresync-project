"""Candidate generation (I-06.05): the value_key → discoverable profiles index."""
from db.indexes import CANDIDATE_INDEXES, create_indexes


def up(db):
    create_indexes(db, CANDIDATE_INDEXES)


def down(db):
    for collection, _, options in CANDIDATE_INDEXES:
        db[collection].drop_index(options["name"])
