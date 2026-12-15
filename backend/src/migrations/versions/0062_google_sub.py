"""SF-046: Google sign-in is bound to the Google account id (`users.google_sub`), filled at sign-up and at each
account's next Google login. Unique, sparse: accounts without Google have no value. Idempotent."""
from db.indexes import GOOGLE_SUB_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, GOOGLE_SUB_INDEXES)


def down(db):
    for collection, _, options in GOOGLE_SUB_INDEXES:
        drop_index(db[collection], options["name"])
