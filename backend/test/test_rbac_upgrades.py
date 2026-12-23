"""Upgrade hints (I-07.13): the smallest plan that would help, in 403 bodies and GET /me/entitlements."""
import pytest

from conftest import auth
from helpers import value_doc
from rbac.assignments import grant
from rbac.service import bump_global_version, compute
from rbac.upgrades import all_upgrades, plans, upgrade_for


def test_roles_carry_a_rank_and_migration_0033_ran(db):
    assert db.schema_migrations.find_one({"_id": "0033_role_rank"})
    assert [(d["_id"], d["rank"]) for d in plans(db)] == [("premium", 2)]


@pytest.mark.parametrize("feature, expected", [
    ("reports.compare", {"plan": "premium", "plan_name": "Premium"}),
    ("suggestions.ai", {"plan": "premium", "plan_name": "Premium"}),
    ("values.max", {"plan": "premium", "plan_name": "Premium", "limit": None}),
    ("suggestions.actions", None),                                           # already on
    ("admin.access", None),                                                      # staff roles are never offered
])
def test_hint_for_a_free_user(db, user, feature, expected):
    ent, _ = compute(db, "u1")
    assert upgrade_for(ent, feature, plans(db)) == expected


def add_plan(db, role_id, rank, **features):
    """A second paid plan, as an admin could add one."""
    premium = db.roles.find_one({"_id": "premium"})
    db.roles.insert_one({**premium, "_id": role_id, "name": role_id.title(), "rank": rank,
                         "features": {**premium["features"], **features}})


def test_a_user_on_a_smaller_plan_is_offered_the_bigger_one_for_more(db, user):
    add_plan(db, "plus", 1, **{"values.max": {"limit": 25}})
    grant(db, "u1", "plus", granted_by="t")
    ent, _ = compute(db, "u1")
    upgrades = all_upgrades(db, ent)
    assert upgrades["values.max"] == {"plan": "premium", "plan_name": "Premium", "limit": None}
    assert "reports.compare" not in upgrades


def test_rank_orders_the_offer(db, user):
    ent, _ = compute(db, "u1")
    add_plan(db, "plus", 3)
    assert upgrade_for(ent, "reports.compare", plans(db))["plan"] == "premium"
    db.roles.update_one({"_id": "plus"}, {"$set": {"rank": 0}})
    assert upgrade_for(ent, "reports.compare", plans(db))["plan"] == "plus"


def test_me_entitlements_lists_upgrades(client, user, headers):
    data = client.get("/me/entitlements", headers=headers).get_json()
    assert data["upgrades"]["reports.compare"] == {"plan": "premium", "plan_name": "Premium"}
    assert "suggestions.actions" not in data["upgrades"]


def test_limit_reached_body_carries_the_hint(client, db, user, headers):
    db.values.insert_many([value_doc(_id=f"v{i}", title=f"V{i}") for i in range(10)])
    res = client.post("/users/u1/values", headers=headers, json={"title": "X", "custom": True, "weight": 3,
                                                                  "color": "#00ff00"})
    assert res.get_json()["upgrade"] == {"plan": "premium", "plan_name": "Premium", "limit": None}


def test_no_plan_helps_means_null(client, db, user):
    features = db.roles.find_one({"_id": "premium"})["features"]
    features["reports.compare"] = {"enabled": False}
    db.roles.update_one({"_id": "premium"}, {"$set": {"features": features}})
    bump_global_version(db)
    res = client.get("/users/u1/reports/compare?a=x&b=y", headers=auth("u1"))
    assert res.status_code == 403 and res.get_json()["upgrade"] is None


def test_admin_api_accepts_rank(client, db):
    from conftest import make_admin
    admin = make_admin(db)
    res = client.post("/api/v1/admin/roles", headers=admin, json={"_id": "family", "name": "Family", "rank": 3,
                                                                   "assignable_by_billing": True})
    assert res.status_code == 201 and db.roles.find_one({"_id": "family"})["rank"] == 3
