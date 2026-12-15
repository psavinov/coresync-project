"""Native-app devices for push (I-15.10): unique push token, per-user and per-session lookups."""
from db.indexes import DEVICE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, DEVICE_INDEXES)


def down(db):
    for collection, _, options in DEVICE_INDEXES:
        drop_index(db[collection], options["name"])
