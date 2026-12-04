"""Object storage, GridFS backend (I-05.11): `storage.files` / `storage.chunks` and the standard GridFS indexes."""
from db.indexes import STORAGE_INDEXES, create_indexes


def up(db):
    create_indexes(db, STORAGE_INDEXES)


def down(db):
    for collection, _, options in STORAGE_INDEXES:
        db[collection].drop_index(options["name"])
