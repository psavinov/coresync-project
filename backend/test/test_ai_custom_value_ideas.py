"""Suggestions for custom values (I-16.07): the goal-ideas API falls back to the AI module (use case 2) when a custom
value has fewer than 3 catalogue ideas; the drafts never repeat the user's goals or the ideas already shown."""
import pytest
from test_suggestions_personal import add_goal, add_value, catalogue, suggest  # noqa: F401  (fixture)

from ai import adapter, schemas, service, templates
from conftest import default_role, set_limit
from rbac import usage


@pytest.fixture
def ada(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    default_role(db, "premium")
    return user


@pytest.mark.parametrize("lang", templates.LANGS)
def test_custom_value_gets_at_least_three_drafts_in_every_language(client, catalogue, ada, lang):  # noqa: F811
    add_value(catalogue, "v1", "Pottery")
    body = suggest(client, "v1", lang=lang).get_json()
    assert body["items"] == [] and body["ai_blocked"] is None
    ai = body["ai"]
    assert ai["kind"] == "draft" and ai["label"] == "ai_suggestion" and ai["use_case"] == "custom_value_ideas"
    assert ai["language"] == lang and ai["output"]["value_id"] == "v1"
    goals = ai["output"]["goals"]
    assert 3 <= len(goals) <= 5
    assert all("Pottery" in g["title"] for g in goals)
    assert all(g["levels"]["min"] and g["levels"]["mid"] and g["levels"]["max"] for g in goals)
    assert all(a["target_level"] in ("min", "mid", "max") for g in goals for a in g["actions"])
    assert usage.usage(catalogue, "u1", "ai.requests_per_day") == 1


def test_same_input_same_drafts_and_cache_is_free(client, catalogue, ada):  # noqa: F811
    add_value(catalogue, "v1", "Pottery")
    first = suggest(client, "v1").get_json()["ai"]
    second = suggest(client, "v1").get_json()["ai"]
    assert second["cached"] is True and second["output"] == first["output"]
    assert usage.usage(catalogue, "u1", "ai.requests_per_day") == 1


def test_drafts_skip_the_users_goals_and_shown_catalogue_ideas(client, catalogue, ada):  # noqa: F811
    add_value(catalogue, "v1", "Pottery")
    add_goal(catalogue, "g1", "Make regular time for Pottery", "v1")
    titles = [g["title"] for g in suggest(client, "v1").get_json()["ai"]["output"]["goals"]]
    assert "Make regular time for Pottery" not in titles and len(titles) == 3

    provider = adapter.get_provider("rules")
    context = {"values": [{"ref": "V1", "title": "Running"}], "goals": [], "request": {"value_ref": "V1"},
               "catalogue": {"goals": [{"title": "Learn something new about Running"}]}}
    out = provider._custom_value_ideas(context, templates.load("custom_value_ideas").strings("en"))
    assert "Learn something new about Running" not in [g["title"] for g in schemas.validate("custom_value_ideas", out)["goals"]]


def test_no_fallback_for_catalogue_values_or_enough_ideas(client, catalogue, ada, monkeypatch):  # noqa: F811
    from suggestions import controller
    add_value(catalogue, "v1", "Family", template_key="family")
    body = suggest(client, "v1").get_json()
    assert body["ai"] is None and body["ai_blocked"] is None                  # a catalogue value: never
    add_value(catalogue, "v2", "Wellness")                                    # custom; keywords map it to health
    body = suggest(client, "v2").get_json()
    assert len(body["items"]) == 3 and body["ai"] is None                     # enough catalogue ideas
    assert usage.usage(catalogue, "u1", "ai.requests_per_day") == 0
    monkeypatch.setattr(controller, "AI_FALLBACK_BELOW", 4)
    body = suggest(client, "v2").get_json()
    shown = {item["title"] for item in body["items"]}
    drafts = [g["title"] for g in body["ai"]["output"]["goals"]]
    assert len(drafts) >= 3 and not shown & set(drafts)


def test_blocked_or_unavailable_ai_still_returns_the_catalogue(client, catalogue, user, db, monkeypatch):  # noqa: F811
    add_value(catalogue, "v1", "Pottery")
    resp = suggest(client, "v1")
    assert resp.status_code == 200
    assert resp.get_json()["ai"] is None and resp.get_json()["ai_blocked"] == "AI_OPT_IN_REQUIRED"
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": True}})
    set_limit(db, "free", "ai.requests_per_day", 0)
    assert suggest(client, "v1").get_json()["ai_blocked"] == "LIMIT_REACHED"   # a plan with 0 AI drafts a day
    default_role(db, "premium")

    def down(*a, **k):
        raise service.AIUnavailable("down")
    monkeypatch.setattr(service, "generate", down)
    body = suggest(client, "v1").get_json()
    assert body["ai"] is None and body["ai_blocked"] is None
