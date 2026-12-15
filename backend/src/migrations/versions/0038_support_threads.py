"""Support mailbox (I-11.13): index ticket messages by email Message-ID, for threading replies."""
from db.indexes import SUPPORT_THREAD_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, SUPPORT_THREAD_INDEXES)


def down(db):
    for collection, _, options in SUPPORT_THREAD_INDEXES:
        drop_index(db[collection], options["name"])
