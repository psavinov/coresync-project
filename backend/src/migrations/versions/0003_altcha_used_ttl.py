"""TTL index for used ALTCHA challenge signatures (I-13.08)."""
from db.indexes import ALTCHA_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, ALTCHA_INDEXES)


def down(db):
    drop_index(db.altcha_used, "ttl_altcha_used")
