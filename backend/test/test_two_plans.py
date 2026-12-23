"""I-07.15: migration 0073 retires Advanced; its holders get Premium and nobody loses a feature."""
import datetime as dt
import importlib

import pytest

from rbac.service import compute
from util.time_util import utcnow

M = importlib.import_module("migrations.versions.0073_two_plans")
LATER = utcnow().replace(microsecond=0) + dt.timedelta(days=20)


@pytest.fixture
def before(db, user):
    """The database as it was: an Advanced role between Free and Premium."""
    premium = db.roles.find_one({"_id": "premium"})
    db.roles.insert_one({**premium, "_id": "advanced", "name": "Advanced", "rank": 1, "features": {
        **premium["features"], "values.max": {"limit": 25}, "suggestions.ai": {"enabled": False}, "ai.requests_per_day": {"limit": 10},
        "retired.feature": {"enabled": True}}})
    return db


def hold(db, user_id, role="advanced", **extra):
    db.role_assignments.insert_one({"_id": f"{user_id}-{role}", "user_id": user_id, "role": role, "source": "manual", "granted_by": "admin",
                                    "granted_at": utcnow(), "expires_at": None, "active": True, **extra})


def live(db, user_id):
    return [(a["role"], a["source"], a["expires_at"]) for a in db.role_assignments.find({"user_id": user_id, "active": True})]


def test_holders_get_premium_with_the_same_source_and_expiry(before):
    db = before
    hold(db, "u1", source="billing", expires_at=LATER)
    had = compute(db, "u1")[0]
    db.subscriptions.insert_one({"_id": "s1", "user_id": "u1", "plan": "advanced", "amount": 299})
    db.plans_catalog.insert_one({"_id": "advanced", "active": True})
    db.flags.insert_one({"_id": "f", "targeting": {"roles": ["advanced", "premium"], "locales": ["es"]}})
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": "advanced"}})
    M.up(db)
    M.up(db)
    assert live(db, "u1") == [("premium", "billing", LATER)] and db.roles.find_one({"_id": "advanced"}) is None
    assert db.subscriptions.find_one({})["plan"] == "premium" and db.subscriptions.find_one({})["amount"] == 299
    assert db.plans_catalog.find_one({"_id": "advanced"})["active"] is False
    assert db.flags.find_one({"_id": "f"})["targeting"] == {"roles": ["premium"], "locales": ["es"]}
    assert db.rbac_settings.find_one({"_id": "global"})["default_role"] == "premium"
    now = compute(db, "u1")[0]
    for key, value in had.features.items():                                       # nobody loses a feature they had
        mine = now.features[key]
        assert mine == value or mine is True or mine is None or (value not in (None, True) and mine > value), key
    M.down(db)


@pytest.mark.parametrize("advanced, premium, kept", [(None, LATER, None), (LATER, LATER - dt.timedelta(days=9), LATER), (LATER, None, None)])
def test_with_both_plans_the_longer_one_stays(before, advanced, premium, kept):
    hold(before, "u1", expires_at=advanced)
    hold(before, "u1", "premium", expires_at=premium)
    M.up(before)
    assert [(role, expires) for role, _, expires in live(before, "u1")] == [("premium", kept)]
    assert before.role_assignments.find_one({"role": "advanced"})["revoked_by"] == "migration:0073"         # the history stays


def test_an_edited_role_that_gives_more_stays_with_its_holders(before):
    role = before.roles.find_one({"_id": "advanced"})
    before.roles.update_one({"_id": "advanced"}, {"$set": {"features": {**role["features"], "social.invites_per_week": {"limit": 500}}}})
    hold(before, "u1")
    M.up(before)
    assert [r for r, *_ in live(before, "u1")] == ["advanced"]
    assert before.roles.find_one({"_id": "advanced"})["assignable_by_billing"] is False
    assert compute(before, "u1")[0].limit("social.invites_per_week") == 500


def test_a_fresh_database_has_two_plans(db):
    M.up(db)
    assert {r["_id"] for r in db.roles.find({})} == {"free", "premium", "moderator", "admin"}
