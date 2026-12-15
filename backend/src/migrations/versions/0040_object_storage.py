"""Object storage, GridFS backend (I-05.11): `storage.files` / `storage.chunks` and the standard GridFS indexes."""
from db.indexes import STORAGE_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, STORAGE_INDEXES)


def down(db):
    for collection, _, options in STORAGE_INDEXES:
        drop_index(db[collection], options["name"])
