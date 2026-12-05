"""CSV/JSON import of values, goals and habits (I-15.14): invalid rows reported, valid rows imported."""
import json
from pathlib import Path

import pytest
from conftest import default_role
from helpers import body

from data_import import parser

TEMPLATES = Path(__file__).resolve().parents[1] / "src" / "data_import" / "templates"

CSV = """value,value_weight,goal,goal_weight,min,mid,max,deadline,action,repeat,level
Health,5,Run a 10 km race,4,5 km,10 km,10 km < 1 h,2027-06-30,Run three times a week,weekly,mid
health,5,run a 10 km race,,,,,,Buy running shoes,,min
Family,9,Weekly dinner,,,,,,,,
Family,4,Weekly dinner,3,,,,31/12/2027,,,
,3,Orphan goal,,,,,,,,
Learning,3,,,,,,,Read daily,daily,
Finance,3,Save,3,,,,,Transfer money,fortnightly,
Spirit,3,Meditate,3,,,,,Sit for 10 minutes,daily,stretch
"""


def preview(client, headers, content, **extra):
    return client.post("/users/u1/import/preview", headers=headers, json={"content": content, **extra})


def run(client, headers, content, **extra):
    return client.post("/users/u1/import", headers=headers, json={"content": content, **extra})


@pytest.fixture(autouse=True)
def plan_with_room(db):
    default_role(db, "premium")


def test_preview_reports_each_row_and_saves_nothing(client, db, headers):
    resp = preview(client, headers, CSV)
    assert resp.status_code == 200
    data = body(resp)
    assert data["format"] == "coresync_csv"
    by_row = {r["row"]: r for r in data["rows"]}
    assert by_row["2"]["status"] == "new" and by_row["2"]["creates"] == ["value", "goal", "action"]
    assert by_row["3"]["creates"] == ["action"]                          # same value and goal, case-insensitive
    assert by_row["4"]["errors"] == [{"field": "value_weight", "code": "BAD_WEIGHT"}]
    assert by_row["5"]["errors"] == [{"field": "deadline", "code": "BAD_DATE"}]
    assert by_row["6"]["errors"] == [{"field": "value", "code": "REQUIRED"}]
    assert by_row["7"]["errors"] == [{"field": "goal", "code": "ACTION_WITHOUT_GOAL"}]
    assert by_row["8"]["errors"] == [{"field": "repeat", "code": "BAD_REPEAT"}]
    assert by_row["9"]["creates"] == ["value", "goal", "action"]         # "stretch" → max
    assert data["summary"] == {"rows": 8, "values": 2, "goals": 2, "actions": 3, "existing": 0, "invalid": 5}
    assert db.values.count_documents({}) == 0


def test_import_creates_valid_rows_and_skips_invalid_ones(client, db, headers):
    resp = run(client, headers, CSV)
    assert resp.status_code == 201
    data = body(resp)
    assert {k: len(v) for k, v in data["created"].items()} == {"values": 2, "goals": 2, "actions": 3}
    health = db.values.find_one({"title": "Health"})
    assert health["weight"] == 5 and health["custom"] is True and health["color"].startswith("#")
    goal = db.goals.find_one({"title": "Run a 10 km race"})
    assert goal["value_id"] == health["_id"] and goal["mid"] == "10 km" and goal["deadline"].year == 2027
    run_action = db.actions.find_one({"summary": "Run three times a week"})
    assert run_action["repeat"] is True and run_action["repeat_rule"] == "weekly" and run_action["type"] == "mid"
    assert run_action["start_date"] is not None
    shoes = db.actions.find_one({"summary": "Buy running shoes"})
    assert shoes["repeat"] is False and shoes["goal_id"] == goal["_id"]
    assert db.actions.find_one({"summary": "Sit for 10 minutes"})["type"] == "max"

    # The imported items work with the regular API.
    values = body(client.get("/users/u1/values?all=true", headers=headers))
    values = values["items"] if isinstance(values, dict) else values         # legacy paths return a bare list
    assert {v["title"] for v in values} == {"Health", "Spirit"}
    [event] = list(db.events.find({"name": "data_imported"}))
    assert event["props"] == {"format": "coresync_csv", "values": 2, "goals": 2, "actions": 3, "invalid": 5}

    again = body(run(client, headers, CSV))                              # importing twice adds nothing
    assert again["created"] == {"values": [], "goals": [], "actions": []}
    assert again["summary"]["existing"] == 3


def test_existing_items_are_reused(client, db, headers):
    db.values.insert_one({"_id": "v1", "user_id": "u1", "title": "Health", "weight": 2, "color": "#000000"})
    db.goals.insert_one({"_id": "g1", "user_id": "u1", "value_id": "v1", "title": "Run a 10 km race", "weight": 3})
    db.actions.insert_one({"_id": "a1", "user_id": "u1", "value_id": "v1", "goal_id": "g1", "summary": "Buy running shoes",
                           "type": "min", "repeat": False})
    data = body(run(client, headers, CSV))
    assert db.values.count_documents({"title": {"$in": ["Health", "health"]}}) == 1
    assert db.values.find_one({"_id": "v1"})["weight"] == 2                  # not overwritten
    assert db.actions.count_documents({"summary": "Buy running shoes"}) == 1
    assert next(r for r in data["rows"] if r["row"] == "3")["status"] == "existing"


def test_the_values_limit_is_reported_per_row(client, db, headers):
    default_role(db, "free")                                             # values.max = 10
    db.values.insert_many([{"_id": f"v{i}", "user_id": "u1", "title": f"V{i}", "weight": 3, "color": "#000000"}
                           for i in range(9)])
    data = body(run(client, headers, "value\nOne\nTwo\nThree\n"))
    assert [r["status"] for r in data["rows"]] == ["new", "invalid", "invalid"]
    assert data["rows"][1]["errors"] == [{"field": "value", "code": "VALUES_LIMIT"}]
    assert db.values.count_documents({"user_id": "u1"}) == 10


def test_json_format(client, db, headers):
    content = (TEMPLATES / "coresync.json").read_text()
    data = body(run(client, headers, content))
    assert data["format"] == "coresync_json"
    assert {k: len(v) for k, v in data["created"].items()} == {"values": 2, "goals": 1, "actions": 2}
    bad = json.dumps({"values": [{"title": "", "goals": [{"title": "x" * 201}]}, "nope"]})
    rows = body(preview(client, headers, bad))["rows"]
    assert [r["row"] for r in rows] == ["values[0].goals[0]", "values[1]"]
    assert {e["code"] for e in rows[0]["errors"]} == {"REQUIRED", "TOO_LONG"}


def test_habit_lists_and_loop_habit_tracker(client, db, headers):
    data = body(run(client, headers, (TEMPLATES / "habits.csv").read_text()))
    assert data["format"] == "habits_csv" and len(data["created"]["actions"]) == 3
    assert db.actions.find_one({"summary": "Call my parents"})["repeat_rule"] == "weekly"

    loop = ("Position,Name,Question,Description,NumRepetitions,Interval,Color\n"
            "001,Drink water,Did you drink 2 litres?,,1,1,#FF0000\n"
            "002,Gym,,,3,7,#00FF00\n"
            "003,Call grandma,,,1,14,#0000FF\n")
    data = body(run(client, headers, loop, group="Loop habits"))
    assert data["format"] == "loop_csv"
    rules = {a["summary"]: a["repeat_rule"] for a in db.actions.find({"summary": {"$in": ["Drink water", "Gym", "Call grandma"]}})}
    assert rules == {"Drink water": "daily", "Gym": "weekly", "Call grandma": "bi-weekly"}
    assert db.goals.find_one({"title": "Drink water"})["min"] == "Did you drink 2 litres?"
    assert db.values.find_one({"title": "Loop habits"})


@pytest.mark.parametrize("content, code", [
    ("just some text\nmore", "UNKNOWN_FORMAT"), ("{bad json", "INVALID_JSON"), ("value,goal\n", "EMPTY_FILE"),
    ("value\n" + "x\n" * (parser.MAX_ROWS + 1), "TOO_MANY_ROWS"), ("habit,frequency\n", "EMPTY_FILE"),
])
def test_unreadable_files(client, headers, content, code):
    resp = preview(client, headers, content)
    assert resp.status_code == 400 and body(resp)["code"] == code


def test_semicolon_csv_and_bom(client, headers):
    data = body(preview(client, headers, "﻿value;goal\nHealth;Sleep 8 hours\n"))
    assert data["rows"][0]["creates"] == ["value", "goal"]


def test_templates_are_public_and_import_cleanly(client, headers):
    for name in ("coresync.csv", "coresync.json", "habits.csv"):
        resp = client.get(f"/api/v1/import/templates/{name}")
        assert resp.status_code == 200 and "attachment" in resp.headers["Content-Disposition"]
        assert body(preview(client, headers, resp.get_data(as_text=True)))["summary"]["invalid"] == 0
    assert client.get("/api/v1/import/templates/../../config.py").status_code == 404
