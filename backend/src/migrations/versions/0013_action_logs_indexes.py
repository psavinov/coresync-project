"""Indexes for check-ins (I-02.01): unique (action_id, occurrence_date) and (user_id, occurrence_date)."""
from db.indexes import ACTION_LOG_INDEXES, create_indexes


def up(db):
    create_indexes(db, ACTION_LOG_INDEXES)


def down(db):
    for collection, _, options in ACTION_LOG_INDEXES:
        db[collection].drop_index(options["name"])
