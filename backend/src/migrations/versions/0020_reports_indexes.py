"""Index for report snapshots (I-02.17): (user_id, created_at desc)."""
from db.indexes import REPORT_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, REPORT_INDEXES)


def down(db):
    for collection, _, options in REPORT_INDEXES:
        drop_index(db[collection], options["name"])
