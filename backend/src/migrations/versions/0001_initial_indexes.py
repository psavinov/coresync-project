"""Create the indexes that `ensure_indexes()` used to create at runtime (I-12.07).

Same keys and options as before, so existing databases are unaffected (create_index
is a no-op for an identical index).
"""
from db.indexes import INITIAL_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, INITIAL_INDEXES)


def down(db):
    for collection, keys, options in INITIAL_INDEXES:
        name = options.get("name") or "_".join(f"{k}_{d}" for k, d in keys)
        drop_index(db[collection], name)
