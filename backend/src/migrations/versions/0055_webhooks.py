"""Outgoing webhooks (I-15.13): indexes for endpoints and the delivery log; the role seed gains
`integrations.webhooks` (Premium). Idempotent."""
from db.indexes import WEBHOOK_INDEXES, create_indexes, drop_index
from rbac.seed import seed


def up(db):
    create_indexes(db, WEBHOOK_INDEXES)
    seed(db)


def down(db):
    for collection, _, options in WEBHOOK_INDEXES:
        drop_index(db[collection], options["name"])
