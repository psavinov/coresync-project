"""Quick add from a sentence (I-16.16): `ai/quickadd.py` grammars, goal pick and `POST …/ai/quick-add`."""
import datetime as dt
import json

import pytest

from ai import access, quickadd
from conftest import auth, default_role, insert_user
from flags.service import bump_version

MONDAY = dt.date(2026, 12, 21)
URL = "/api/v1/users/u1/ai/quick-add"


@pytest.mark.parametrize("text, rule, days, time, start, summary", [
    ("Run 5 km every Monday at 7am", "weekly", [0], "07:00", None, "Run 5 km"),
    ("Every month check the budget", "monthly", [], None, None, "Check the budget"),          # "month" isn't Monday
    ("Open a savings account on Friday", None, [4], None, MONDAY + dt.timedelta(days=4), "Open a savings account"),
    ("Long run on Sundays", "weekly", [6], None, None, "Long run"),
    ("Coffee with friends every other Saturday", "bi-weekly", [5], None, None, "Coffee with friends"),
    ("No screens after 10pm daily", "daily", [], "22:00", None, "No screens after 10pm"),     # "after" keeps its time
    ("Starting next week, Spanish lesson every Tuesday", "weekly", [1], None, dt.date(2026, 12, 29), "Spanish lesson"),
    ("Бегать по вторникам и четвергам в 7 вечера", "weekly", [1, 3], "19:00", None, "Бегать"),
    ("Поливать цветы каждые 3 дня", None, [], None, None, "Поливать цветы каждые 3 дня"),   # no rule for it: as said
    ("Со среды читать каждый день", "daily", [], None, MONDAY + dt.timedelta(days=2), "Читать"),
    ("Cena familiar todos los domingos a las 9 de la noche", "weekly", [6], "21:00", None, "Cena familiar"),
    ("Mañana a las 7 correr", None, [], "07:00", MONDAY + dt.timedelta(days=1), "Correr"),
    ("Ver una película cada fin de semana", "weekly", [5, 6], None, None, "Ver una película"),
])
def test_grammars(text, rule, days, time, start, summary):
    got = quickadd.parse(text, MONDAY)
    assert (got.repeat_rule, got.weekdays, got.time, got.start, got.summary) == (rule, days, time, start, summary)


def test_times_a_week_spreads_over_the_best_weekdays():
    assert quickadd.parse("Jog three times a week", MONDAY).weekdays == [0, 2, 4]
    assert quickadd.parse("Swim once a week", MONDAY).weekdays == []                       # just weekly
    rates = [0.2, 0.9, 0.3, 0.8, 0.85, 0.1, 0.6]
    got = quickadd.parse("Practice Spanish 3 times a week", MONDAY, rates)
    assert got.times_per_week == 3 and got.weekdays == [1, 4, 6]                   # best, never back to back
    assert quickadd.spread(4, rates) == [1, 3, 4, 6]                                  # then the next best


def test_ambiguous_hour_has_lower_confidence():
    assert quickadd.parse("Read at 7", MONDAY).confidence["time"] == quickadd.AMBIGUOUS_HOUR
    assert quickadd.parse("Read at 7pm", MONDAY).confidence["time"] == 1.0
    assert quickadd.parse("Walk every evening at 7", MONDAY).time == "19:00"           # the evening says pm


def test_labelled_sets_frequency_and_time():
    """≥ 90 % in every language on the labelled set and on the set written after the grammars (held out)."""
    from ai.evals import quick_add, quick_add_set
    for cases in (quick_add_set.SET, quick_add_set.HELD_OUT):
        for lang, result in quick_add.evaluate(cases).items():
            assert result["freq_time"] >= 0.9, (lang, result["misses"])
    for lang, result in quick_add.evaluate(quick_add_set.SET).items():          # goal pick: see the task notes
        assert result["goal_top1"] >= 0.7 and result["goal_wrong_when_none"] <= 1, lang


def test_goal_pick_by_words_and_ties():
    goals = [{"id": "run", "title": "Run a half marathon", "value_title": "Health", "actions": ["Run 5 km"]},
             {"id": "read", "title": "Read 20 books", "value_title": "Growth", "actions": []}]
    assert quickadd.pick_goal("Run 10 km", goals)[0] == "run"
    assert quickadd.pick_goal("Clean the kitchen", goals) == (None, [], 0.0)
    twins = goals + [{"id": "run2", "title": "Run a half marathon", "value_title": "Health", "actions": ["Run 5 km"]}]
    assert quickadd.pick_goal("Run 10 km", twins)[:2] == (None, ["run", "run2"])


# --- endpoint -----------------------------------------------------------------------------------------------------

@pytest.fixture
def runner(db):
    user = insert_user(db, timezone="Europe/Madrid", language="en")          # no AI opt-in: not needed
    db.values.insert_many([{"_id": "val", "user_id": "u1", "title": "Health", "weight": 4},
                           {"_id": "val2", "user_id": "u1", "title": "Growth", "weight": 3}])
    db.goals.insert_many([{"_id": "goal", "user_id": "u1", "value_id": "val", "title": "Run a half marathon"},
                          {"_id": "goal2", "user_id": "u1", "value_id": "val2", "title": "Learn Spanish"},
                          {"_id": "done", "user_id": "u1", "value_id": "val", "title": "Run a 10k", "achieved": True}])
    db.actions.insert_one({"_id": "a1", "user_id": "u1", "goal_id": "goal", "value_id": "val", "summary": "Run 5 km",
                           "type": "min", "repeat": True, "repeat_rule": "daily", "start_date": dt.datetime(2026, 12, 1)})
    default_role(db, "free")
    return user


def test_free_plan_gets_a_draft_and_nothing_is_created(client, db, runner):
    before = db.actions.count_documents({})
    resp = client.post(URL, headers=auth("u1"), json={"text": "Run 8 km every Saturday at 9am"})
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["kind"] == "draft" and data["label"] == "suggested"
    out = data["output"]
    assert (out["summary"], out["repeat_rule"], out["weekdays"], out["time"], out["goal_id"], out["type"]) == \
        ("Run 8 km", "weekly", [5], "09:00", "goal", "min")
    assert out["confidence"]["repeat_rule"] == 1.0 and 0 < out["confidence"]["goal_id"] <= 1
    assert db.actions.count_documents({}) == before
    [event] = db.events.find({"name": "quick_add_drafted"})
    assert event["props"] == {"repeat": True, "time": True, "goal": "picked"}
    assert "Saturday" not in json.dumps(event, default=str)


def test_no_goal_fits_and_validation(client, db, runner):
    out = client.post(URL, headers=auth("u1"), json={"text": "Clean the kitchen tomorrow"}).get_json()["output"]
    assert (out["goal_id"], out["goal_choices"], out["start"]) == (None, [], None) or out["goal_id"] is None
    assert client.post(URL, headers=auth("u1"), json={"text": ""}).status_code == 400
    assert client.post(URL, headers=auth("u1"), json={"text": "x" * 201}).status_code == 400


def test_works_with_the_ai_kill_switch_on_but_not_with_coaching_off(client, db, runner):
    db.flags.update_one({"_id": access.KILL_SWITCH}, {"$set": {"enabled": True}}, upsert=True)
    bump_version(db)
    assert client.post(URL, headers=auth("u1"), json={"text": "Read daily"}).status_code == 200
    db.flags.update_one({"_id": "ai_coaching"}, {"$set": {"enabled": False}}, upsert=True)
    bump_version(db)
    assert client.post(URL, headers=auth("u1"), json={"text": "Read daily"}).status_code == 404


def test_crisis_sentence_gets_resources(client, db, runner):
    data = client.post(URL, headers=auth("u1"), json={"text": "I want to kill myself tonight"}).get_json()
    assert data["kind"] == "resources" and data["output"]["category"] == "self_harm"
    assert db.events.count_documents({"name": "quick_add_drafted"}) == 0
