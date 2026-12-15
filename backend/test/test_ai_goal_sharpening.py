"""Goal sharpening (I-16.06): `POST /users/<id>/ai/goal-sharpening` returns an editable draft (or catalogue ideas
when no AI answer comes within 10 s); nothing is ever created by it."""
import copy
import time

import pytest
from ai_fixtures import seed
from test_suggestions_personal import RAW

from ai import adapter
from conftest import auth, default_role, set_limit
from rbac import usage
from suggestions import repository
from suggestions.importer import run_import

URL = "/api/v1/users/u1/ai/goal-sharpening"


@pytest.fixture
def ada(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    user = seed(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    db.values.update_one({"_id": "val-family"}, {"$set": {"template_key": "family"}})
    default_role(db, "premium")
    yield user
    repository.clear_cache()


def post(client, title="Have dinner with my family", value_id="val-family", **extra):
    return client.post(URL, json={"title": title, "value_id": value_id, **extra}, headers=auth("u1"))


def counts(db):
    return {c: db[c].count_documents({"user_id": "u1"}) for c in ("values", "goals", "actions")}


def test_returns_a_measurable_draft_and_creates_nothing(client, db, ada):
    before = counts(db)
    resp = post(client)
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["kind"] == "draft" and data["label"] == "ai_suggestion" and data["use_case"] == "goal_sharpening"
    out = data["output"]
    assert out["title"] == "Have dinner with my family"
    assert out["levels"] == {"min": "Once a month", "mid": "Every other week", "max": "Every week, phones away"}
    assert 1 <= len(out["actions"]) <= 3
    assert counts(db) == before                                                  # suggest, never act
    assert usage.usage(db, "u1", "ai.requests_per_day") == 1


def test_vague_goal_without_a_catalogue_match_gets_generic_levels_and_starters(client, db, ada):
    out = post(client, title="get healthier", value_id="val-health").get_json()["output"]
    assert out["levels"]["min"] and out["levels"]["mid"] and out["levels"]["max"]
    assert out["actions"]


def test_timeout_falls_back_to_catalogue_ideas(client, db, ada, monkeypatch):
    class Slow(adapter.Provider):
        name = "slow"

        def generate(self, request):
            time.sleep(request.timeout_seconds + 0.5)
            return {}
    monkeypatch.setattr(adapter, "INTERACTIVE_TIMEOUT_SECONDS", 0.05)          # 10 s in production
    monkeypatch.setitem(client.application.config, "ai_provider", "slow")
    monkeypatch.setitem(adapter._REGISTRY, "slow", Slow)
    started = time.monotonic()
    resp = post(client)
    assert time.monotonic() - started < 2
    data = resp.get_json()
    assert resp.status_code == 200 and data["kind"] == "fallback"
    assert [i["id"] for i in data["items"]] == ["family.weekly-dinner", "family.call-parents"]
    assert usage.usage(db, "u1", "ai.requests_per_day") == 0                    # refunded


def test_gates(client, db, ada):
    assert post(client, value_id="nope").status_code == 404
    assert post(client, title="").status_code == 400
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": False}})
    assert post(client).get_json()["code"] == "AI_OPT_IN_REQUIRED"
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    default_role(db, "free")
    set_limit(db, "free", "ai.requests_per_day", 0)
    assert post(client).get_json()["code"] == "LIMIT_REACHED"


def test_sensitive_title_gets_resources(client, db, ada):
    data = post(client, title="I want to end my life").get_json()
    assert data["kind"] == "resources" and data["output"]["resources"]
