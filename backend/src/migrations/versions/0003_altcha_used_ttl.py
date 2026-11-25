"""TTL index for used ALTCHA challenge signatures (I-13.08)."""
from db.indexes import ALTCHA_INDEXES, create_indexes


def up(db):
    create_indexes(db, ALTCHA_INDEXES)


def down(db):
    db.altcha_used.drop_index("ttl_altcha_used")
