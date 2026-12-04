"""Social collections (I-06.01, plans/06 §6.3): match candidates, invites, contacts, blocks, cooldowns, conversations,
messages and abuse reports, with the indexes that keep the social graph consistent."""
from db.indexes import SOCIAL_INDEXES, create_indexes
from social import COLLECTIONS


def up(db):
    existing = set(db.list_collection_names())
    for name in COLLECTIONS:
        if name not in existing:
            db.create_collection(name)
    create_indexes(db, SOCIAL_INDEXES)


def down(db):
    for collection, _, options in SOCIAL_INDEXES:
        db[collection].drop_index(options["name"])
