"""Billing (plan 10, E-10.04): indexes for `billing_customers`, `subscriptions` and `billing_events` (TTL 1 year).
`plans_catalog` and `billing_settings` are written by `python -m scripts.stripe_sync`. Idempotent."""
from db.indexes import BILLING_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, BILLING_INDEXES)


def down(db):
    for collection, _, options in BILLING_INDEXES:
        drop_index(db[collection], options["name"])
