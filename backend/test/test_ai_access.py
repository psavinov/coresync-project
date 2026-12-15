"""AI quotas and kill switch (I-16.04): `ai.requests_per_day` per role, the `ai_kill_switch` flag, refunds;
opt-in (I-16.05): consent `ai_suggestions`, off by default."""
import json

import pytest
from ai_fixtures import TODAY, seed
from flask import g

from ai import access, service
from conftest import default_role, set_limit
from flags.service import bump_version
from rbac import usage
from rbac.seed import ROLE_MATRIX


@pytest.fixture
def ctx(app, db):
    """A request context with the seeded AI user signed in (check_limit reads g.current_user)."""
    user = seed(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    user["ai_opt_in"] = True
    with app.test_request_context("/"):
        g.current_user = user
        yield user


def explain(db, user):
    return access.run(db, user, "report_explanation", {"value_id": "val-family"}, today=TODAY)


def kill(db, on=True):
    db.flags.update_one({"_id": access.KILL_SWITCH}, {"$set": {"enabled": on}})
    bump_version(db)


def test_role_matrix_quotas():
    limits = {role: ROLE_MATRIX[role]["features"]["ai.requests_per_day"]["limit"]
              for role in ("free", "advanced", "premium")}
    assert limits == {"free": 3, "advanced": 10, "premium": 30}


def test_migration_seeds_the_kill_switch_off(db):
    flag = db.flags.find_one({"_id": access.KILL_SWITCH})
    assert flag["enabled"] is False and flag["rollout"] == 100
    assert not access.seed_flag(db)                                         # idempotent
    assert db.roles.find_one({"_id": "premium"})["features"]["ai.requests_per_day"] == {"limit": 30}


def test_free_plan_gets_limit_reached_with_upgrade_hint(db, ctx):
    set_limit(db, "free", access.QUOTA, 0)                                  # a plan without AI drafts
    with pytest.raises(access.Blocked) as exc:
        explain(db, ctx)
    body, status = exc.value.response
    body = json.loads(body)
    assert status == 403 and body["code"] == "LIMIT_REACHED" and body["feature"] == "ai.requests_per_day"
    assert body["limit"] == 0 and body["upgrade"]["plan"] == "advanced"


def test_advanced_gets_ten_fresh_drafts_a_day(db, ctx):
    default_role(db, "advanced")
    for n in range(10):
        db.ai_cache.delete_many({})                                         # fresh draft each time
        assert explain(db, ctx)["cached"] is False
    assert usage.usage(db, "u1", access.QUOTA) == 10
    db.ai_cache.delete_many({})
    with pytest.raises(access.Blocked) as exc:
        explain(db, ctx)
    assert json.loads(exc.value.response[0])["code"] == "LIMIT_REACHED"
    assert json.loads(exc.value.response[0])["resets_at"]


def test_cache_hits_and_failures_are_refunded(db, ctx, monkeypatch):
    default_role(db, "advanced")
    assert explain(db, ctx)["cached"] is False
    assert explain(db, ctx)["cached"] is True and explain(db, ctx)["cached"] is True
    assert usage.usage(db, "u1", access.QUOTA) == 1                         # only the fresh draft counted

    def down(*args, **kwargs):
        raise service.AIUnavailable("provider down")
    monkeypatch.setattr(service, "generate", down)
    with pytest.raises(service.AIUnavailable):
        explain(db, ctx)
    assert usage.usage(db, "u1", access.QUOTA) == 1


def test_safety_answers_do_not_count(db, ctx):
    default_role(db, "advanced")
    result = access.run(db, ctx, "goal_sharpening", {"title": "I want to kill myself", "value_id": "val-health"},
                        today=TODAY)
    assert result["kind"] == "resources" and usage.usage(db, "u1", access.QUOTA) == 0


def test_kill_switch_stops_everyone_including_background_jobs(db, ctx):
    default_role(db, "premium")
    kill(db)
    for quota in (True, False):
        with pytest.raises(access.Blocked) as exc:
            access.run(db, ctx, "report_explanation", {"value_id": "val-family"}, quota=quota, today=TODAY)
        body, status = exc.value.response
        assert status == 503 and json.loads(body)["code"] == "AI_DISABLED"
    assert usage.usage(db, "u1", access.QUOTA) == 0 and db.ai_cache.count_documents({}) == 0
    kill(db, on=False)
    g.pop("_flags", None)                                                   # flags are memoised per request
    assert explain(db, ctx)["kind"] == "draft"


def test_env_setting_kills_without_a_flag(db, ctx, app, monkeypatch):
    default_role(db, "premium")
    monkeypatch.setitem(app.config, "ai_disabled", "1")
    assert access.killed(ctx, db)
    with pytest.raises(access.Blocked):
        explain(db, ctx)


def test_background_runs_skip_the_quota(db, ctx):
    result = access.run(db, ctx, "weekly_summary", quota=False, today=TODAY)   # free plan, no quota
    assert result["kind"] == "draft" and usage.usage(db, "u1", access.QUOTA) == 0


def test_opt_in_is_required_even_with_quota_and_for_jobs(db, ctx):
    default_role(db, "premium")
    ctx["ai_opt_in"] = False
    for quota in (True, False):
        with pytest.raises(access.Blocked) as exc:
            access.run(db, ctx, "weekly_summary", quota=quota, today=TODAY)
        body, status = exc.value.response
        assert status == 403 and json.loads(body)["code"] == "AI_OPT_IN_REQUIRED"
    assert usage.usage(db, "u1", access.QUOTA) == 0


def test_opt_in_is_off_by_default_and_follows_the_consent(client, db, user, headers):
    from auth.consents import consent_versions
    with client.application.app_context():
        assert consent_versions()["ai_suggestions"]
    assert not access.opted_in(db.users.find_one({"_id": "u1"}))
    resp = client.post("/users/u1/consents", json={"kind": "ai_suggestions", "granted": True}, headers=headers)
    assert resp.status_code == 201
    assert access.opted_in(db.users.find_one({"_id": "u1"}))
    db.ai_cache.insert_one({"_id": "k", "user_id": "u1", "use_case": "weekly_summary", "result": {}})
    client.post("/users/u1/consents", json={"kind": "ai_suggestions", "granted": False}, headers=headers)
    assert not access.opted_in(db.users.find_one({"_id": "u1"}))
    assert db.ai_cache.count_documents({"user_id": "u1"}) == 0              # withdrawing forgets cached drafts
    from db.model.user import User
    assert json.loads(User(**db.users.find_one({"_id": "u1"})).to_json())["ai_opt_in"] is False   # session profile
