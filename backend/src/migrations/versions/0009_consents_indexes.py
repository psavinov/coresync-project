"""Index for the consent audit trail (I-05.14)."""
from db.indexes import CONSENT_INDEXES, create_indexes


def up(db):
    create_indexes(db, CONSENT_INDEXES)


def down(db):
    for collection, _, options in CONSENT_INDEXES:
        db[collection].drop_index(options["name"])
