"""Report explanations (I-16.08): `POST /users/<id>/ai/report-explanation` explains a value's status with the user's
own numbers only."""
import re

import pytest
from ai_fixtures import seed

from ai import context as ctx
from conftest import auth, default_role, insert_user, set_limit
from util.time_util import local_now, resolve_timezone

URL = "/api/v1/users/u1/ai/report-explanation"


@pytest.fixture
def ada(db):
    user = seed(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    default_role(db, "premium")
    return user


def post(client, value_id="val-family", user="u1", **extra):
    return client.post(f"/api/v1/users/{user}/ai/report-explanation", json={"value_id": value_id, **extra},
                       headers=auth(user))


def test_explains_with_the_users_own_numbers_only(client, db, ada):
    # Someone else's data with tempting titles must never leak into Ada's explanation.
    insert_user(db, user_id="u2", email="bob@example.com", ai_opt_in=True)
    db.values.insert_one({"_id": "bob-val", "user_id": "u2", "title": "Bob's secret hobby", "weight": 5})
    db.goals.insert_one({"_id": "bob-goal", "user_id": "u2", "value_id": "bob-val", "title": "Bob's goal", "weight": 5})

    resp = post(client)
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["kind"] == "draft" and data["label"] == "ai_suggestion" and data["use_case"] == "report_explanation"
    out = data["output"]
    assert out["value_id"] == "val-family" and "value_ref" not in out          # alias mapped back to the real id

    with client.application.app_context():
        today = local_now(resolve_timezone(ada)).date()
        context = ctx.build(db, ada, today, "report_explanation", request={"value_id": "val-family"})
    family = next(v for v in context.data["values"] if v["ref"] == context.ref_of("val-family"))
    assert out["status"] == family["status"]
    text = " ".join([out["text"], *out["facts"]])
    assert "Bob" not in text and "secret" not in text
    allowed = {str(n) for n in (family["importance_pct"], family["effort_pct"], family["weight"], family["goals"])}
    month = context.data["stats"]["month"]["values"].get(family["ref"]) or {}
    allowed |= {str(month.get("done")), str(month.get("expected")), "4"}          # "last 4 weeks"
    assert set(re.findall(r"\d+", text)) <= allowed                               # every number is one of Ada's
    assert "Family" in out["text"]


def test_language_from_body_or_profile(client, db, ada):
    assert post(client, lang="ru").get_json()["language"] == "ru"
    db.users.update_one({"_id": "u1"}, {"$set": {"language": "es"}})
    assert post(client).get_json()["language"] == "es"


def test_gates_and_errors(client, db, ada):
    assert post(client, value_id="nope").status_code == 404
    assert post(client, user="u1", value_id={"$ne": None}).status_code == 400
    insert_user(db, user_id="u2", email="bob@example.com")
    db.values.insert_one({"_id": "bob-val", "user_id": "u2", "title": "Bob", "weight": 5})
    assert post(client, value_id="bob-val").status_code == 404                    # not Ada's value
    resp = client.post(URL, json={"value_id": "val-family"}, headers=auth("u2"))
    assert resp.status_code == 403                                                # another user's path
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": False}})
    resp = post(client)
    assert resp.status_code == 403 and resp.get_json()["code"] == "AI_OPT_IN_REQUIRED"


def test_free_plan_and_unavailable(client, db, ada, monkeypatch):
    from ai import service
    default_role(db, "free")
    set_limit(db, "free", "ai.requests_per_day", 0)
    resp = post(client)
    assert resp.status_code == 403 and resp.get_json()["code"] == "LIMIT_REACHED"
    default_role(db, "premium")

    def down(*a, **k):
        raise service.AIUnavailable("down")
    monkeypatch.setattr(service, "generate", down)
    resp = post(client)
    assert resp.status_code == 503 and resp.get_json()["code"] == "AI_UNAVAILABLE"


def test_openapi_lists_the_ai_error_codes():
    from api_docs.openapi import build_spec
    from app_factory import create_app
    spec = build_spec(create_app({"TESTING": True}))
    op = spec["paths"]["/api/v1/users/{user_id}/ai/report-explanation"]["post"]
    assert {"AI_OPT_IN_REQUIRED", "LIMIT_REACHED"} <= set(op["x-error-codes"]["403"])
    assert {"AI_DISABLED", "AI_UNAVAILABLE"} <= set(op["x-error-codes"]["503"])
