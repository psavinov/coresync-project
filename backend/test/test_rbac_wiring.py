"""Report and suggestion features follow the tier matrix (I-07.14, plans/07 §7.8)."""
import datetime as dt

import pytest
from freezegun import freeze_time

from conftest import auth, default_role, set_feature
from helpers import goal_doc, value_doc
from rbac import seed
from rbac.service import bump_global_version
from report import weekly
from suggestions import personal


def set_feature(db, role, key, value):
    features = db.roles.find_one({"_id": role})["features"]
    features[key] = value
    db.roles.update_one({"_id": role}, {"$set": {"features": features}})
    bump_global_version(db)


def code(res):
    return res.status_code, (res.get_json() or {}).get("code"), (res.get_json() or {}).get("feature")


@pytest.fixture
def stubs(monkeypatch):
    seen = {}

    def goals(db, user_id, value, lang, limit, horizon=None):
        seen["goal_limit"] = limit
        return {"items": []}

    monkeypatch.setattr(personal, "goal_suggestions", goals)
    monkeypatch.setattr(personal, "action_suggestions", lambda *a, **k: {"items": []})
    return seen


@pytest.fixture
def planning(db, user):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())


# --- matrix -------------------------------------------------------------------------------------------------------

def test_matrix_has_goals_shown_and_migration_0032_ran(db):
    assert db.schema_migrations.find_one({"_id": "0032_seed_goals_shown"})
    assert db.roles.find_one({"_id": "free"})["features"]["suggestions.goals_shown"] == {"limit": 5}
    assert db.roles.find_one({"_id": "premium"})["features"]["suggestions.goals_shown"] == {"limit": None}


def test_an_admin_edited_role_only_gains_the_new_key(db):
    features = db.roles.find_one({"_id": "free"})["features"]
    features.pop("suggestions.goals_shown")
    features["values.max"] = {"limit": 7}
    db.roles.update_one({"_id": "free"}, {"$set": {"features": features, "updated_by": "user:admin"}})
    seed.seed(db)
    stored = db.roles.find_one({"_id": "free"})["features"]
    assert stored["values.max"] == {"limit": 7} and stored["suggestions.goals_shown"] == {"limit": 5}


# --- reports ------------------------------------------------------------------------------------------------------

def test_compare_is_a_paid_feature(client, db, user, headers):
    assert code(client.get("/users/u1/reports/compare?a=x&b=y", headers=headers)) == \
        (403, "FEATURE_NOT_AVAILABLE", "reports.compare")
    assert code(client.get("/users/u1/reports/why?a=x&b=y", headers=headers))[1] == "FEATURE_NOT_AVAILABLE"
    assert client.get("/users/u1/reports/why", headers=headers).status_code == 200      # latest change stays free
    default_role(db, "advanced")
    assert client.get("/users/u1/reports/compare?a=x&b=y", headers=headers).status_code == 404   # past the gate


def test_reports_enabled(client, db, user, headers):
    assert client.get("/users/u1/report", headers=headers).status_code == 200
    set_feature(db, "free", "reports.enabled", {"enabled": False})
    assert code(client.get("/users/u1/report", headers=headers))[:2] == (403, "FEATURE_NOT_AVAILABLE")
    assert client.post("/users/u1/reports", headers=headers, json={}).status_code == 403


@freeze_time("2026-05-30 10:00:00")
def test_auto_weekly_only_on_paid_tiers(app, db, user):
    db.sessions.insert_one({"_id": "s1", "user_id": "u1", "last_used_at": dt.datetime(2026, 5, 29)})
    run_at = dt.datetime(2026, 5, 31, 16, 0)
    assert weekly.create_weekly(db, "u1", run_at) == "not_in_plan"
    assert db.reports.count_documents({}) == 0
    default_role(db, "advanced")
    with app.app_context():
        assert weekly.create_weekly(db, "u1", run_at)["trigger"] == "weekly"


# --- suggestions --------------------------------------------------------------------------------------------------

def test_free_sees_five_goal_ideas_paid_sees_what_it_asks_for(client, db, planning, headers, stubs):
    assert client.get("/users/u1/suggestions/goals?value_id=v1&limit=20", headers=headers).status_code == 200
    assert stubs["goal_limit"] == 5
    client.get("/users/u1/suggestions/goals?value_id=v1&limit=3", headers=headers)
    assert stubs["goal_limit"] == 3
    default_role(db, "advanced")
    client.get("/users/u1/suggestions/goals?value_id=v1&limit=20", headers=headers)
    assert stubs["goal_limit"] == 20


def test_goal_ideas_can_be_switched_off(client, db, planning, headers, stubs):
    set_feature(db, "free", "suggestions.goals", {"enabled": False})
    assert code(client.get("/users/u1/suggestions/goals?value_id=v1", headers=headers)) == \
        (403, "FEATURE_NOT_AVAILABLE", "suggestions.goals")


def test_action_ideas_are_on_every_plan_but_still_gated(client, db, planning, headers, stubs):
    assert client.get("/users/u1/suggestions/actions?goal_id=g1", headers=headers).status_code == 200   # beta: Free
    set_feature(db, "free", "suggestions.actions", {"enabled": False})
    assert code(client.get("/users/u1/suggestions/actions?goal_id=g1", headers=headers)) == \
        (403, "FEATURE_NOT_AVAILABLE", "suggestions.actions")


def test_setup_wizard_gets_action_ideas_without_the_feature(client, db, planning, headers, stubs):
    """B-054: while the first-run wizard is open, a plan without action ideas gets them for the goals it created, and
    only those."""
    set_feature(db, "free", "suggestions.actions", {"enabled": False})
    db.users.update_one({"_id": "u1"}, {"$set": {"onboarding": {"status": "in_progress", "step": 4,
                                                                 "value_ids": ["v1"], "goal_ids": ["g1"]}}})
    assert client.get("/users/u1/suggestions/actions?goal_id=g1", headers=headers).status_code == 200
    assert code(client.get("/users/u1/suggestions/actions?goal_id=g2", headers=headers)) == \
        (403, "FEATURE_NOT_AVAILABLE", "suggestions.actions")
    db.users.update_one({"_id": "u1"}, {"$set": {"onboarding.status": "done"}})
    assert code(client.get("/users/u1/suggestions/actions?goal_id=g1", headers=headers)) == \
        (403, "FEATURE_NOT_AVAILABLE", "suggestions.actions")


def test_requests_per_day(client, db, planning, user, stubs):
    set_feature(db, "free", "suggestions.requests_per_day", {"limit": 2})
    headers = auth(user["_id"])
    url = "/users/u1/suggestions/goals?value_id=v1"
    assert [client.get(url, headers=headers).status_code for _ in range(2)] == [200, 200]
    res = client.get(url, headers=headers)
    data = res.get_json()
    assert (res.status_code, data["code"], data["feature"], data["limit"]) == (403, "LIMIT_REACHED",
                                                                                 "suggestions.requests_per_day", 2)
    assert data["resets_at"]
    # a refused feature doesn't use up the quota; events aren't requests
    assert client.post("/users/u1/suggestions/events", headers=headers, json={"events": []}).status_code != 403
