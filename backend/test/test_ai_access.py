"""AI quotas and kill switch (I-16.04): `ai.requests_per_day` per role, the `ai_kill_switch` flag, refunds."""
import json

import pytest
from ai_fixtures import TODAY, seed
from flask import g

from ai import access, service
from conftest import default_role
from flags.service import bump_version
from rbac import usage
from rbac.seed import ROLE_MATRIX


@pytest.fixture
def ctx(app, db):
    """A request context with the seeded AI user signed in (check_limit reads g.current_user)."""
    user = seed(db)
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
    assert limits == {"free": 0, "advanced": 3, "premium": 20}


def test_migration_seeds_the_kill_switch_off(db):
    flag = db.flags.find_one({"_id": access.KILL_SWITCH})
    assert flag["enabled"] is False and flag["rollout"] == 100
    assert not access.seed_flag(db)                                         # idempotent
    assert db.roles.find_one({"_id": "premium"})["features"]["ai.requests_per_day"] == {"limit": 20}


def test_free_plan_gets_limit_reached_with_upgrade_hint(db, ctx):
    with pytest.raises(access.Blocked) as exc:
        explain(db, ctx)
    body, status = exc.value.response
    body = json.loads(body)
    assert status == 403 and body["code"] == "LIMIT_REACHED" and body["feature"] == "ai.requests_per_day"
    assert body["limit"] == 0 and body["upgrade"]["plan"] == "advanced"


def test_advanced_gets_three_fresh_drafts_a_day(db, ctx):
    default_role(db, "advanced")
    for n in range(3):
        db.ai_cache.delete_many({})                                         # fresh draft each time
        assert explain(db, ctx)["cached"] is False
    assert usage.usage(db, "u1", access.QUOTA) == 3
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
