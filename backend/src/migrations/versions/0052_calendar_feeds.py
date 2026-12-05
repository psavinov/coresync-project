"""Private ICS calendar feeds (I-15.08): one per user (`_id` = token hash; unique user index)."""
from db.indexes import CALENDAR_FEED_INDEXES, create_indexes


def up(db):
    create_indexes(db, CALENDAR_FEED_INDEXES)


def down(db):
    for collection, _, options in CALENDAR_FEED_INDEXES:
        db[collection].drop_index(options["name"])
