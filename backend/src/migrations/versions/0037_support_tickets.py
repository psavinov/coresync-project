"""Support tickets (I-14.11): the `support_tickets` collection and its indexes."""
from db.indexes import SUPPORT_INDEXES, create_indexes, drop_index


def up(db):
    if "support_tickets" not in set(db.list_collection_names()):
        db.create_collection("support_tickets")
    create_indexes(db, SUPPORT_INDEXES)


def down(db):
    for collection, _, options in SUPPORT_INDEXES:
        drop_index(db[collection], options["name"])
