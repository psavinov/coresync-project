"""Deletion ledger (I-12.14): entries expire KEEP_DAYS after the deletion (longer than any backup is kept)."""
from db.indexes import create_indexes, drop_index
from util.deletion_ledger import COLLECTION, KEEP_DAYS

SPEC = [(COLLECTION, [("deleted_at", 1)], {"expireAfterSeconds": KEEP_DAYS * 86400, "name": "ttl_deleted_at"})]


def up(db):
    create_indexes(db, SPEC)


def down(db):
    drop_index(db[COLLECTION], "ttl_deleted_at")
