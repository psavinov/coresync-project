"""SF-042: `trial_claims` (one free trial per address) expires its entries with a TTL index. Idempotent. No backfill:
claims are keyed with SECRET_KEY, which migrations don't load, and no trial was sold before this release (billing is
off in the beta); every trial from now on is claimed when Stripe reports it (`billing.service.sync_subscription`)."""
from db.indexes import TRIAL_CLAIM_INDEXES, create_indexes, drop_index


def up(db):
    create_indexes(db, TRIAL_CLAIM_INDEXES)


def down(db):
    for collection, _, options in TRIAL_CLAIM_INDEXES:
        drop_index(db[collection], options["name"])
