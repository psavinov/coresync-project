"""Indexes for remembered login devices (I-11.05)."""
from db.indexes import LOGIN_DEVICE_INDEXES, create_indexes


def up(db):
    create_indexes(db, LOGIN_DEVICE_INDEXES)


def down(db):
    for collection, _, options in LOGIN_DEVICE_INDEXES:
        db[collection].drop_index(options["name"])
