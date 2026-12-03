"""Per-user goal (I-03.08) and action (I-03.09) suggestions."""
import copy

import pytest

from conftest import auth
from suggestions import repository
from suggestions.importer import run_import
from suggestions.personal import map_custom_value, words
from conftest import default_role


@pytest.fixture(autouse=True)
def paid_plan(db):
    """These tests cover the feature itself; the plan gate (I-07.14) is tested in test_rbac_wiring.py."""
    default_role(db, "premium")


def goal(gid, title, values, mid=None, **extra):
    return {"id": gid, "value_keys": values, "i18n": {"en": {"title": title, "min": "a", "mid": mid or "b", "max": "c"}},
            **extra}


RAW = {"values": [
    {"id": "health", "category": "health", "i18n": {
        "en": {"title": "Health", "description": "Physical and mental well-being.", "keywords": ["wellness", "fitness"]},
        "ru": {"title": "Здоровье", "description": "Благополучие.", "keywords": ["спорт"]}}},
    {"id": "energy", "category": "health", "i18n": {
        "en": {"title": "Energy", "description": "Strength and drive.", "keywords": ["vitality", "stamina"]}}},
    {"id": "family", "category": "relationships", "i18n": {
        "en": {"title": "Family", "description": "The people closest to you.", "keywords": ["home", "kinship"]},
        "es": {"title": "Familia", "description": "Los más cercanos.", "keywords": ["hogar"]}}},
], "goals": [
    goal("health.walk-8000-steps", "Walk 8,000 steps a day", ["health", "energy"]),
    goal("health.run-10k", "Run a 10 km race", ["health"], horizon="1y"),
    goal("health.sleep-7-hours", "Sleep 7+ hours a night", ["health"]),
    goal("energy.morning-stretch", "Stretch for 10 minutes every morning", ["energy"]),
    {"id": "family.weekly-dinner", "value_keys": ["family"], "i18n": {
        "en": {"title": "Have a weekly family dinner", "min": "Once a month", "mid": "Every other week",
               "max": "Every week, phones away"},
        "es": {"title": "Cenar en familia cada semana", "min": "Una vez al mes", "mid": "Cada dos semanas",
               "max": "Cada semana, sin móviles"}}},
    goal("family.call-parents", "Call my parents regularly", ["family"]),
], "actions": [
    {"id": "health.run-10k.buy-shoes", "goal_template_ids": ["health.run-10k"], "target_level": "min",
     "i18n": {"en": {"summary": "Buy running shoes"}, "ru": {"summary": "Купить кроссовки"}}},
    {"id": "health.run-10k.run-twice-a-week", "goal_template_ids": ["health.run-10k"], "target_level": "mid",
     "repeat_rule": "weekly", "duration_minutes": 40, "i18n": {"en": {"summary": "Run twice a week"}}},
    {"id": "health.run-10k.sign-up-race", "goal_template_ids": ["health.run-10k"], "target_level": "max",
     "i18n": {"en": {"summary": "Sign up for a 10 km race"}}},
    {"id": "health.run-10k.long-run", "goal_template_ids": ["health.run-10k"], "target_level": "mid",
     "repeat_rule": "weekly", "i18n": {"en": {"summary": "Do one long run every weekend"}}},
    {"id": "health.sleep-7-hours.bedtime", "goal_template_ids": ["health.sleep-7-hours"], "target_level": "mid",
     "repeat_rule": "daily", "i18n": {"en": {"summary": "Go to bed at the same time"}}},
    {"id": "family.weekly-dinner.invite", "goal_template_ids": ["family.weekly-dinner"], "target_level": "min",
     "i18n": {"en": {"summary": "Pick a date and invite everyone"}}},
]}


@pytest.fixture
def catalogue(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    return db


def add_value(db, vid, title, template_key=None, user_id="u1"):
    db.values.insert_one({"_id": vid, "user_id": user_id, "title": title, "weight": 3, "color": "#123456",
                          "custom": template_key is None, "template_key": template_key, "archived_at": None})


def add_goal(db, gid, title, value_id, template_id=None, archived=False):
    db.goals.insert_one({"_id": gid, "user_id": "u1", "value_id": value_id, "title": title, "weight": 3,
                         "template_id": template_id, "archived_at": "2026-01-01" if archived else None})


def suggest(client, value_id, **params):
    query = "&".join(f"{k}={v}" for k, v in {"value_id": value_id, **params}.items())
    return client.get(f"/users/u1/suggestions/goals?{query}", headers=auth("u1"))


def ids(resp):
    assert resp.status_code == 200, resp.get_json()
    return [i["id"] for i in resp.get_json()["items"]]


def test_linked_value_gets_its_templates_localized(client, catalogue, user):
    add_value(catalogue, "v1", "Familia", template_key="family")
    resp = suggest(client, "v1", lang="es")
    body = resp.get_json()
    assert ids(resp) == ["family.weekly-dinner", "family.call-parents"]   # editorial order
    assert body["matched_by"] == "template" and body["value_keys"] == ["family"] and body["lang"] == "es"
    dinner = body["items"][0]
    assert dinner == {"id": "family.weekly-dinner", "value_keys": ["family"], "title": "Cenar en familia cada semana",
                      "min": "Una vez al mes", "mid": "Cada dos semanas", "max": "Cada semana, sin móviles",
                      "horizon": "ongoing", "default_weight": 3, "tags": [], "lang": "es"}
    assert body["items"][1]["lang"] == "en"   # no Spanish yet: English fallback


def test_custom_value_running_maps_to_health_templates(client, catalogue, user):
    add_value(catalogue, "v1", "Running")
    body = suggest(client, "v1").get_json()
    assert body["matched_by"] == "keywords" and body["value_keys"][0] == "health"
    assert body["items"][0]["id"].startswith("health.")
    assert all("health" in i["value_keys"] for i in body["items"])


def test_custom_value_in_another_language_and_no_match(client, catalogue, user):
    add_value(catalogue, "v1", "Спорт и бег")
    assert suggest(client, "v1").get_json()["value_keys"] == ["health"]
    add_value(catalogue, "v2", "Stamina")
    assert suggest(client, "v2").get_json()["value_keys"] == ["energy"]
    add_value(catalogue, "v3", "Origami")
    body = suggest(client, "v3").get_json()
    assert body["value_keys"] == [] and body["items"] == []


def test_goals_the_user_already_has_are_left_out(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    add_goal(catalogue, "g1", "Whatever I called it", "v1", template_id="health.run-10k")
    add_goal(catalogue, "g2", "sleep 7 hours a night", "v1")                     # fuzzy title match
    add_goal(catalogue, "g3", "Walk 8,000 steps a day", "v1", archived=True)      # archived: suggest again
    assert ids(suggest(client, "v1")) == ["health.walk-8000-steps"]


def test_limit_validation_and_access(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    assert len(ids(suggest(client, "v1", limit=1))) == 1
    assert len(ids(suggest(client, "v1", limit="x"))) == 3
    assert client.get("/users/u1/suggestions/goals", headers=auth("u1")).status_code == 400
    assert suggest(client, "nope").status_code == 404
    add_value(catalogue, "v9", "Health", template_key="health", user_id="u2")
    assert suggest(client, "v9").status_code == 404                               # another user's value
    assert client.get("/users/u2/suggestions/goals?value_id=v9", headers=auth("u1")).status_code == 403
    assert client.get("/api/v1/users/u1/suggestions/goals?value_id=v1").status_code == 401


def test_words_and_mapping_helpers():
    assert words("Running, swimmers & the sea") == {"run", "swim", "sea"}
    values = [{"_id": "health", "i18n": {"en": {"title": "Health", "keywords": ["fitness"]}}},
              {"_id": "fitness-club", "i18n": {"en": {"title": "Fitness", "keywords": []}}}]
    assert map_custom_value("fitness", values, []) == ["fitness-club", "health"]   # title beats keyword
    assert map_custom_value("", values, []) == []


# ------------------------------------------------------------------ actions (I-03.09)

def add_action(db, aid, summary, goal_id, template_id=None):
    db.actions.insert_one({"_id": aid, "user_id": "u1", "goal_id": goal_id, "value_id": "v1", "summary": summary,
                           "type": "mid", "template_id": template_id, "archived_at": None})


def suggest_actions(client, goal_id, **params):
    query = "&".join(f"{k}={v}" for k, v in {"goal_id": goal_id, **params}.items())
    return client.get(f"/users/u1/suggestions/actions?{query}", headers=auth("u1"))


def test_actions_by_goal_template_with_the_requested_level_first(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    add_goal(catalogue, "g1", "My race", "v1", template_id="health.run-10k")
    resp = suggest_actions(client, "g1", level="mid", lang="ru")
    body = resp.get_json()
    assert ids(resp) == ["health.run-10k.run-twice-a-week", "health.run-10k.long-run",
                         "health.run-10k.buy-shoes", "health.run-10k.sign-up-race"]
    assert body["matched_by"] == "template" and body["level"] == "mid" and body["lang"] == "ru"
    assert body["items"][0] == {"id": "health.run-10k.run-twice-a-week", "goal_template_ids": ["health.run-10k"],
                                "summary": "Run twice a week", "target_level": "mid", "repeat_rule": "weekly",
                                "duration_minutes": 40, "lang": "en"}
    assert body["items"][2]["summary"] == "Купить кроссовки" and body["items"][2]["lang"] == "ru"
    assert ids(suggest_actions(client, "g1", level="max"))[0] == "health.run-10k.sign-up-race"
    assert len(ids(suggest_actions(client, "g1"))) == 4   # default limit 5, no level preference


def test_actions_for_an_own_goal_come_from_its_values_templates(client, catalogue, user):
    add_value(catalogue, "v1", "Running")            # custom value → health
    add_goal(catalogue, "g1", "Get fit", "v1")
    got = ids(suggest_actions(client, "g1", level="min", limit=10))
    assert got[0] == "health.run-10k.buy-shoes"
    assert "health.sleep-7-hours.bedtime" in got and "family.weekly-dinner.invite" not in got
    assert suggest_actions(client, "g1").get_json()["matched_by"] == "value"


def test_actions_the_goal_already_has_are_left_out(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    add_goal(catalogue, "g1", "My race", "v1", template_id="health.run-10k")
    add_action(catalogue, "a1", "anything", "g1", template_id="health.run-10k.buy-shoes")
    add_action(catalogue, "a2", "Run twice a week!", "g1")
    assert ids(suggest_actions(client, "g1", level="mid")) == ["health.run-10k.long-run", "health.run-10k.sign-up-race"]


def test_action_suggestions_validation_and_access(client, catalogue, user):
    add_value(catalogue, "v1", "Health", template_key="health")
    add_goal(catalogue, "g1", "My race", "v1", template_id="health.run-10k")
    assert len(ids(suggest_actions(client, "g1", limit=2))) == 2
    assert client.get("/users/u1/suggestions/actions", headers=auth("u1")).status_code == 400
    assert suggest_actions(client, "g1", level="huge").status_code == 400
    assert suggest_actions(client, "missing").status_code == 404
    add_goal(catalogue, "g2", "Archived", "v1", archived=True)
    assert suggest_actions(client, "g2").status_code == 404
    assert client.get("/api/v1/users/u1/suggestions/actions?goal_id=g1").status_code == 401
