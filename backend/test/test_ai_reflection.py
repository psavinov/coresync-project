"""Skip reasons, obstacle themes and reflection prompts (I-16.15)."""
import datetime as dt
import json
from zoneinfo import ZoneInfo

import pytest

from ai import themes
from conftest import auth, default_role, insert_user
from util.time_util import local_now

MADRID = ZoneInfo("Europe/Madrid")
URL = "/api/v1/users/u1/ai/reflection"
SECRET = "Zanzibar-7781"           # a word only a note contains: it must never reach the AI context or cache


# --- themes -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, theme", [
    ("Work ran late again", "time"), ("Не выспалась", "energy"), ("Se me olvidó", "forgot"),
    ("Planes changed? no: plans changed, friends came over", "plans_changed"), ("Было лень", "motivation"),
    ("Feeling under the weather", "energy"),        # not the weather: plans_changed doesn't match it
    ("Meh", None), ("", None)])
def test_lexicon_themes(text, theme):
    found = themes.infer(text)
    assert (found[0] if found else None) == theme
    if found:
        assert found[2] == "lexicon" and 0 < found[1] <= 1


def test_lexicon_rarely_names_the_wrong_theme_on_unseen_notes():
    """Precision guard on the eval set nobody tuned on (accuracy needs the worker's sentence model; see the module
    notes in ai/themes.py and `python -m ai.evals.skip_themes`)."""
    from ai.evals import skip_themes
    for lang, result in skip_themes.evaluate(None).items():
        assert result["n"] >= 30 and result["wrong"] <= 1, (lang, result["misses"])


def _daily(aid="walk", days_ago=30):
    start = dt.datetime.combine(dt.date(2026, 12, 9) - dt.timedelta(days=days_ago), dt.time(7, 0))
    return {"_id": aid, "repeat": True, "repeat_rule": "daily", "start_date": start}


def _skip(aid, day, reason=None, inferred=None):
    return {"action_id": aid, "occurrence_date": day.isoformat(), "status": "skipped", "reason": reason,
            "reason_inferred": inferred}


def test_counts_and_the_dominant_theme():
    today = dt.date(2026, 12, 9)
    days = [today - dt.timedelta(days=n) for n in range(1, 29)]
    logs = ([{"action_id": "walk", "occurrence_date": d.isoformat(), "status": "done"} for d in days[3:20]]
            + [_skip("walk", days[0], "time"), _skip("walk", days[1], None, "time"), _skip("walk", days[2], "energy"),
               _skip("walk", days[25], "energy")])                    # 3 recent skips (+ missed 20..24 is older)
    found = themes.counts([_daily()], logs, today)
    assert found["walk"]["themes"] == {"energy": 2, "time": 2} and found["walk"]["skipped"] == 3
    assert themes.dominant(found["walk"]) == "time"                    # a tie: the order of THEMES decides
    assert themes.dominant({"skipped": 1, "missed": 0, "themes": {"time": 3}}) is None        # one slip only
    assert themes.dominant({"skipped": 2, "missed": 1, "themes": {"time": 1}}) is None        # one reason only
    assert themes.dominant({"skipped": 3, "missed": 0, "themes": {"time": 2, "energy": 1, "forgot": 2}}) is None
    assert themes.dominant({"skipped": 3, "missed": 0, "themes": {"other": 3}}) is None       # nothing to ask


# --- check-in API -------------------------------------------------------------------------------------------------

@pytest.fixture
def walker(db):
    """A daily walk (reminder off) under Health, due every day for 5 weeks."""
    user = insert_user(db, timezone="Europe/Madrid", ai_opt_in=True, language="en")
    today = local_now(MADRID).date()
    db.values.insert_one({"_id": "val", "user_id": "u1", "title": "Health", "weight": 4})
    db.goals.insert_one({"_id": "goal", "user_id": "u1", "value_id": "val", "title": "Move more", "weight": 3})
    db.actions.insert_one({"_id": "walk", "user_id": "u1", "goal_id": "goal", "value_id": "val", "type": "min",
                           "summary": "Evening walk", "repeat": True, "repeat_rule": "daily", "version": 1,
                           "start_date": dt.datetime.combine(today - dt.timedelta(days=35), dt.time(0, 0))})
    default_role(db, "advanced")
    return user


def _check_in(client, day, status="skipped", **body):
    return client.post("/api/v1/users/u1/actions/walk/logs", headers=auth("u1"),
                       json={"date": day.isoformat(), "status": status, **body})


def test_skip_works_as_before_and_takes_an_optional_chip(client, db, walker):
    today = local_now(MADRID).date()
    resp = _check_in(client, today)
    assert resp.status_code == 201 and resp.get_json()["reason"] is None
    resp = _check_in(client, today, reason="energy")                  # the chip, after the one-tap skip
    assert resp.status_code == 200 and resp.get_json()["reason"] == "energy"
    events = list(db.events.find({"name": "check_in_recorded"}))
    assert [e["props"].get("reason") for e in events] == [None, "energy"]
    assert _check_in(client, today, reason="weather").status_code == 400
    resp = _check_in(client, today, status="done", reason="energy")    # done: no reason kept
    assert resp.get_json()["reason"] is None and db.action_logs.find_one()["reason"] is None


def test_note_theme_is_inferred_only_with_ai_opt_in_and_never_over_a_chip(client, db, walker):
    today = local_now(MADRID).date()
    body = _check_in(client, today, note="Forgot again, sorry").get_json()
    assert (body["reason"], body["reason_inferred"]) == (None, "forgot") and body["reason_score"] == 1.0
    body = _check_in(client, today, note="Forgot again, sorry", reason="other").get_json()
    assert (body["reason"], body["reason_inferred"], body["reason_score"]) == ("other", None, None)
    db.users.update_one({"_id": "u1"}, {"$set": {"ai_opt_in": False}})
    yesterday = today - dt.timedelta(days=1)
    assert _check_in(client, yesterday, note="Forgot again").get_json()["reason_inferred"] is None
    assert "Forgot" not in json.dumps([e["props"] for e in db.events.find()])


def test_crisis_note_gets_the_resources_card_and_nothing_is_kept_about_it(client, db, walker):
    today = local_now(MADRID).date()
    resp = _check_in(client, today, note="I want to die, everything is pointless")
    body = resp.get_json()
    assert resp.status_code == 201 and body["support"]["category"] == "self_harm"
    assert body["support"]["message"] and body["support"]["resources"]
    log = db.action_logs.find_one()
    assert "support" not in log and log["reason_inferred"] is None and "self_harm" not in json.dumps(log, default=str)
    assert "self_harm" not in json.dumps([e["props"] for e in db.events.find()])
    assert "support" not in _check_in(client, today, note="Tired").get_json()


# --- reflection prompt --------------------------------------------------------------------------------------------

@pytest.fixture
def forgetful(db, walker):
    """Three skips in the last week, two of them "forgot" (a chip and an inferred note), one note with a secret."""
    today = local_now(MADRID).date()
    rows = [(1, "forgot", None, f"Forgot, {SECRET}"), (2, None, "forgot", "forgot again"), (3, "time", None, None)]
    for days, reason, inferred, note in rows:
        day = today - dt.timedelta(days=days)
        db.action_logs.insert_one({"user_id": "u1", "action_id": "walk", "goal_id": "goal", "value_id": "val",
                                   "occurrence_date": day.isoformat(), "status": "skipped", "reason": reason,
                                   "reason_inferred": inferred, "note": note})
    return walker


def test_reflection_asks_about_the_dominant_reason_with_its_remedy(client, db, forgetful):
    resp = client.get(URL, headers=auth("u1"))
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert data["use_case"] == "reflection_prompt" and data["kind"] == "draft"
    [item] = data["output"]["items"]
    assert item == {"action_id": "walk", "theme": "forgot", "remedy": "reminder", "to_time": None, "value_id": None,
                    "text": "“Evening walk” keeps slipping your mind. Would a reminder help?"}
    assert data["actions"]["walk"]["goal_id"] == "goal"
    db.actions.update_one({"_id": "walk"}, {"$set": {"notify": True}})
    db.ai_cache.delete_many({})
    [item] = client.get(URL, headers=auth("u1")).get_json()["output"]["items"]
    assert "even with a reminder" in item["text"]


def test_motivation_points_to_the_value(client, db, forgetful):
    db.action_logs.update_many({}, {"$set": {"reason": "motivation", "reason_inferred": None}})
    [item] = client.get(URL, headers=auth("u1")).get_json()["output"]["items"]
    assert (item["theme"], item["remedy"], item["value_id"]) == ("motivation", "value", "val")
    assert "for Health?" in item["text"]


def test_no_note_text_reaches_the_ai_context_or_cache(client, db, forgetful):
    from ai import context as ctx
    with client.application.app_context():
        for use_case in ("reflection_prompt", "weekly_summary"):
            data = ctx.build(db, forgetful, local_now(MADRID).date(), use_case).data
            assert SECRET not in json.dumps(data, default=str) and "Forgot," not in json.dumps(data, default=str)
            assert data["reasons"] == {"A1": {"theme": "forgot", "count": 2, "reasons": 3, "skipped": 3,
                                              "missed": data["reasons"]["A1"]["missed"], "reminder": False}}
    client.get(URL, headers=auth("u1"))
    assert db.ai_cache.count_documents({}) >= 1
    assert SECRET not in json.dumps(list(db.ai_cache.find()), default=str)


def test_not_now_and_gates(client, db, forgetful):
    path = "/api/v1/users/u1/ai/drafts/reflection_prompt/walk/dismiss"
    assert client.put(path, headers=auth("u1")).status_code == 200
    assert client.get(URL, headers=auth("u1")).get_json()["output"]["items"] == []
    assert client.delete(path, headers=auth("u1")).status_code == 200
    assert len(client.get(URL, headers=auth("u1")).get_json()["output"]["items"]) == 1
    default_role(db, "free")
    assert client.get(URL, headers=auth("u1")).get_json()["code"] == "FEATURE_NOT_AVAILABLE"


def test_weekly_summary_asks_the_same_question(client, db, forgetful):
    from ai import service
    with client.application.app_context():
        out = service.generate(db, forgetful, "weekly_summary", today=local_now(MADRID).date())["output"]
    assert out["suggestion"] == "“Evening walk” keeps slipping your mind. Would a reminder help?"


def test_demo_seed_reasons_scenario(client, db):
    from scripts import seed_coaching_demo as demo
    insert_user(db, email="premium@coresync.me", timezone="Europe/Madrid")
    default_role(db, "premium")
    assert demo.main(["--email", "premium@coresync.me", "--scenario", "reasons"], db=db, out=lambda _: None,
                     config={"dev_mode": True}) == 0
    [item] = client.get(URL, headers=auth("u1")).get_json()["output"]["items"]
    assert (item["theme"], item["remedy"]) == ("forgot", "reminder") and "Coaching demo · Stretch" in item["text"]
