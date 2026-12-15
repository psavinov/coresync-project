"""RBAC collections and indexes (I-07.03, plans/07 §7.4): roles, role_assignments, rbac_settings, usage_counters
(TTL) and the insert-only audit_log. Roles themselves are seeded by `scripts/seed_roles.py` (I-07.04)."""
from db.indexes import RBAC_COLLECTIONS, RBAC_INDEXES, create_indexes, drop_index


def up(db):
    existing = set(db.list_collection_names())
    for name in RBAC_COLLECTIONS:
        if name not in existing:
            db.create_collection(name)
    create_indexes(db, RBAC_INDEXES)


def down(db):
    for collection, _, options in RBAC_INDEXES:
        drop_index(db[collection], options["name"])
