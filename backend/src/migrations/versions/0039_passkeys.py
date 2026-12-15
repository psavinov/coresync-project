"""Passkeys (I-13.20): the `passkeys` and `webauthn_challenges` collections and their indexes."""
from db.indexes import PASSKEY_INDEXES, create_indexes, drop_index


def up(db):
    existing = set(db.list_collection_names())
    for name in ("passkeys", "webauthn_challenges"):
        if name not in existing:
            db.create_collection(name)
    create_indexes(db, PASSKEY_INDEXES)


def down(db):
    for collection, _, options in PASSKEY_INDEXES:
        drop_index(db[collection], options["name"])
