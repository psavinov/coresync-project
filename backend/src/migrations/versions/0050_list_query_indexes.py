"""Indexes found missing by the list-query review (I-12.19): every read behind a GET endpoint was explained against
the production indexes (`scripts/explain_queries.py`); these were the collection scans on user-sized collections."""
from db.indexes import LIST_QUERY_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, LIST_QUERY_INDEXES)


def down(db):
    for collection, _, options in LIST_QUERY_INDEXES:
        drop_index(db[collection], options["name"])
