"""RBAC collections and indexes (I-07.03): migration 0030 creates them and the indexes behave as intended."""
import datetime

import pymongo
import pytest

from db.indexes import RBAC_COLLECTIONS, RBAC_INDEXES, missing_indexes
from migrations.runner import MigrationRunner, discover

VERSION = "0030_rbac_collections"


@pytest.fixture
def migrated(db):
    MigrationRunner(db).upgrade(VERSION)
    return db


def test_migration_creates_collections_and_indexes(migrated):
    assert set(RBAC_COLLECTIONS) <= set(migrated.list_collection_names())
    assert missing_indexes(migrated, RBAC_INDEXES) == []
    names = {name for c in ("role_assignments", "usage_counters", "audit_log")
             for name in migrated[c].index_information()}
    assert {"uniq_active_user_role", "user_revoked", "role_active", "ttl_usage_counters", "at", "actor_at",
            "target_at"} <= names
    ttl = migrated.usage_counters.index_information()["ttl_usage_counters"]
    assert ttl["expireAfterSeconds"] == 0


def test_one_active_assignment_per_user_and_role(migrated):
    ra = migrated.role_assignments
    ra.insert_one({"user_id": "u1", "role": "premium", "active": True})
    with pytest.raises(pymongo.errors.DuplicateKeyError):
        ra.insert_one({"user_id": "u1", "role": "premium", "active": True})
    ra.insert_one({"user_id": "u1", "role": "admin", "active": True})        # another role is fine
    ra.insert_one({"user_id": "u2", "role": "premium", "active": True})      # another user is fine
    now = datetime.datetime.now(datetime.UTC)
    ra.update_one({"user_id": "u1", "role": "premium"}, {"$set": {"revoked_at": now}, "$unset": {"active": ""}})
    ra.insert_one({"user_id": "u1", "role": "premium", "active": True})      # revoked history doesn't block
    assert ra.count_documents({"user_id": "u1", "role": "premium"}) == 2


def test_migration_is_reversible_and_rerunnable(migrated):
    runner = MigrationRunner(migrated)
    runner.downgrade(VERSION)
    assert "uniq_active_user_role" not in migrated.role_assignments.index_information()
    runner.upgrade(VERSION)
    assert missing_indexes(migrated, RBAC_INDEXES) == []


def test_version_is_discovered():
    assert VERSION in [m.version for m in discover()]
