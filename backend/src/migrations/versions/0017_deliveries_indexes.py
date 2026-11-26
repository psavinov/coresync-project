"""Indexes for delivery records (I-11.06): unique (notification_id, channel), retry scan, per user."""
from db.indexes import DELIVERY_INDEXES, create_indexes


def up(db):
    create_indexes(db, DELIVERY_INDEXES)


def down(db):
    for collection, _, options in DELIVERY_INDEXES:
        db[collection].drop_index(options["name"])
