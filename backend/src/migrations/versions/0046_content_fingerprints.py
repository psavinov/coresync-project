"""Content filters (I-06.10): `content_fingerprints` for the same-text-to-many spam check (TTL 7 days)."""
from db.indexes import CONTENT_INDEXES, create_indexes, drop_index


def up(db):
    if "content_fingerprints" not in set(db.list_collection_names()):
        db.create_collection("content_fingerprints")
    create_indexes(db, CONTENT_INDEXES)


def down(db):
    for collection, _, options in CONTENT_INDEXES:
        drop_index(db[collection], options["name"])
