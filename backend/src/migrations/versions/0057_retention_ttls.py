"""SF-036: the staff audit log gets an end date: a TTL index expires entries 2 years after they were written
(docs/privacy/retention.md). Orphan support tickets are purged by the daily retention job (no index needed). Idempotent."""
from db.indexes import AUDIT_RETENTION_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, AUDIT_RETENTION_INDEXES)


def down(db):
    for collection, _, options in AUDIT_RETENTION_INDEXES:
        drop_index(db[collection], options["name"])
