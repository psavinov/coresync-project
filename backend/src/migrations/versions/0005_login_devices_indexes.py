"""Indexes for remembered login devices (I-11.05)."""
from db.indexes import LOGIN_DEVICE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, LOGIN_DEVICE_INDEXES)


def down(db):
    for collection, _, options in LOGIN_DEVICE_INDEXES:
        drop_index(db[collection], options["name"])
