"""Idempotency-Key records for creates (I-15.05): TTL on `expires_at` (24 h) and a user index for erasure."""
from db.indexes import IDEMPOTENCY_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, IDEMPOTENCY_INDEXES)


def down(db):
    for collection, _, options in IDEMPOTENCY_INDEXES:
        drop_index(db[collection], options["name"])
