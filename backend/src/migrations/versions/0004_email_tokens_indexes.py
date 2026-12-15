"""Indexes for email link tokens (I-11.03)."""
from db.indexes import EMAIL_TOKEN_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, EMAIL_TOKEN_INDEXES)


def down(db):
    for collection, _, options in EMAIL_TOKEN_INDEXES:
        drop_index(db[collection], options["name"])
