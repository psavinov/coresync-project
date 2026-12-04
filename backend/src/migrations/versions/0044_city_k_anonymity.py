"""k-anonymity (I-06.07): index for counting discoverable people per city."""
from db.indexes import ALIAS_INDEXES, create_indexes


def up(db):
    create_indexes(db, ALIAS_INDEXES)


def down(db):
    for collection, _, options in ALIAS_INDEXES:
        db[collection].drop_index(options["name"])
