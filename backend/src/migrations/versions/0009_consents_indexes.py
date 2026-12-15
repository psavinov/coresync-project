"""Index for the consent audit trail (I-05.14)."""
from db.indexes import CONSENT_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, CONSENT_INDEXES)


def down(db):
    for collection, _, options in CONSENT_INDEXES:
        drop_index(db[collection], options["name"])
