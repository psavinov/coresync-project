"""Rollout flags delivered with the entitlements (I-14.09)."""
from flags import rollout
from migrations.runner import discover

import pytest


@pytest.fixture(autouse=True)
def seeded_social(db):
    """These tests are about the seeded state: undo conftest's "social on" (BR-17)."""
    db.flags.update_one({"_id": "social"}, {"$set": {"enabled": False, "rollout": 0, "targeting": {"cohorts": ["beta"]}}})


def test_seed_creates_missing_flags_once_and_never_overwrites(db):
    assert db.flags.count_documents({}) == 9             # migrations 0035, 0056 (ai_kill_switch), 0066 (RI-002), 0067, 0068 ran
    db.flags.delete_many({})
    assert rollout.seed(db) == ["sse", "canvas_map", "report_v2", "social", "report_simulator", "report_recap",
                               "ai_coaching", "ai_semantic"]
    db.flags.update_one({"_id": "sse"}, {"$set": {"enabled": False, "updated_by": "admin"}})
    version = db.flag_settings.find_one({"_id": "global"})["version"]
    assert rollout.seed(db) == []
    assert db.flags.find_one({"_id": "sse"})["enabled"] is False
    assert db.flag_settings.find_one({"_id": "global"})["version"] == version
    social = db.flags.find_one({"_id": "social"})
    assert (social["enabled"], social["rollout"], social["targeting"]["cohorts"]) == (False, 0, ["beta"])


def test_me_entitlements_carries_flags_and_a_kill_switch_shows_on_next_load(client, db, user, headers):
    rollout.seed(db)
    flags = client.get("/me/entitlements", headers=headers).get_json()["flags"]
    assert flags == {"sse": True, "canvas_map": True, "report_v2": True, "social": False, "ai_kill_switch": False,
                     "report_simulator": True, "report_recap": True, "ai_coaching": True,
                     "ai_semantic": True}
    db.flags.update_one({"_id": "report_v2"}, {"$set": {"enabled": False}})
    db.flag_settings.update_one({"_id": "global"}, {"$inc": {"version": 1}})
    assert client.get("/me/entitlements", headers=headers).get_json()["flags"]["report_v2"] is False


def test_beta_cohort_sees_social_once_enabled(client, db, user, headers):
    rollout.seed(db)
    db.flags.update_one({"_id": "social"}, {"$set": {"enabled": True, "rollout": 100}})
    db.flag_settings.update_one({"_id": "global"}, {"$inc": {"version": 1}})
    assert client.get("/me/entitlements", headers=headers).get_json()["flags"]["social"] is False
    db.users.update_one({"_id": user["_id"]}, {"$set": {"cohorts": ["beta"]}})
    assert client.get("/me/entitlements", headers=headers).get_json()["flags"]["social"] is True


def test_migration_is_registered():
    assert any(m.version.startswith("0035_rollout_flags") for m in discover())
