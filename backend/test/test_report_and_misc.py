import datetime
import runpy
import sys
from unittest import mock

from freezegun import freeze_time

import flask
from conftest import APP, SRC
from helpers import body, goal_doc, value_doc


# ---------------------------------------------------------------------- report

def _codes(report):
    return {i["code"]: i for i in report["insights"]["problems"]}


@freeze_time("2024-05-10")
def test_report_full(client, db, headers):
    """The old ?v=1 scenarios, asserted on the v2 payload (the legacy branch went in I-02.25)."""
    db.values.insert_many([
        value_doc(_id="v1", weight=5),
        value_doc(_id="v2", weight=1, title="Lonely"),
    ])
    db.goals.insert_many([
        goal_doc(_id="g1", value_id="v1", weight=5, deadline=datetime.datetime(2024, 1, 1)),
        goal_doc(_id="g2", value_id="v1", weight=3, min="", mid="", max=""),
    ])
    resp = client.get("/users/u1/report", headers=headers)
    assert resp.status_code == 200
    found = _codes(body(resp))
    assert found["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v2"]
    assert found["GOALS_OVERDUE"]["entity_ids"] == ["g1"]
    assert found["GOALS_WITHOUT_TARGETS"]["params"]["missing"] == {"g2": ["min", "mid", "max"]}
    assert "FOCUS" not in found                        # 1 of 2 high is not "more than half"; 1 of 2 low < 70 %
    assert set(body(resp)["metrics"]["by_value"]) == {"v1", "v2"}


def test_report_legacy_param_is_ignored(client, db, headers):
    db.values.insert_one(value_doc())
    r = body(client.get("/users/u1/report?v=1", headers=headers))
    assert "algorithm_version" in r and "values_coefficients" not in r


def test_report_priority_flags(client, db, headers):
    db.values.insert_many([value_doc(_id=f"v{i}", weight=1) for i in range(4)])
    db.goals.insert_many([goal_doc(_id=f"g{i}", value_id="v0", weight=5) for i in range(3)])
    reasons = _codes(body(client.get("/users/u1/report", headers=headers)))["FOCUS"]["params"]["reasons"]
    assert "many_high_priority_goals" in reasons and "many_low_priority_values" in reasons


def test_report_with_goal_missing_targets(client, db, headers):
    db.values.insert_one(value_doc())
    goal = goal_doc()
    for key in ("min", "mid", "max"):
        goal.pop(key)
    db.goals.insert_one(goal)
    resp = client.get("/users/u1/report", headers=headers)
    assert resp.status_code == 200
    assert _codes(body(resp))["GOALS_WITHOUT_TARGETS"]["entity_ids"] == [goal["_id"]]


@freeze_time("2024-05-10")
def test_report_too_many_lifetime_goals_ignores_deadlined(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(_id=f"g{i}", deadline=datetime.datetime(2030, 1, 1)) for i in range(6)])
    focus = _codes(body(client.get("/users/u1/report", headers=headers))).get("FOCUS")
    assert not focus or "too_many_ongoing_goals" not in focus["params"]["reasons"]


def test_report_too_many_lifetime_goals(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(_id=f"g{i}") for i in range(6)])
    focus = _codes(body(client.get("/users/u1/report", headers=headers)))["FOCUS"]
    assert "too_many_ongoing_goals" in focus["params"]["reasons"] and focus["entity_ids"] == ["v1"]


# -------------------------------------------------------------- default values

def test_default_values_public(client, db):
    db.default_values.insert_many([{"_id": "d1", "title": "Family", "description": "x"}])
    resp = client.get("/default_values")
    assert resp.status_code == 200
    assert body(resp) == [{"_id": "d1", "title": "Family", "description": "x"}]


def test_default_values_empty(client, db):
    assert body(client.get("/default_values")) == []


# ------------------------------------------------------------------ app & infra

def test_ping(client):
    resp = client.get("/ping")
    assert resp.status_code == 200 and resp.get_data(as_text=True) == "pong"


def test_all_routes_registered():
    rules = {(r.rule, m) for r in APP.url_map.iter_rules() for m in r.methods}
    expected = {
        ("/auth/login", "POST"), ("/auth/refresh", "POST"), ("/auth/google", "POST"), ("/auth/fb", "POST"),
        ("/users", "POST"), ("/users/<user_id>", "PATCH"), ("/users/<user_id>", "DELETE"),
        ("/users/<user_id>/values", "GET"), ("/users/<user_id>/values", "POST"),
        ("/users/<user_id>/values/<value_id>", "PATCH"), ("/users/<user_id>/values/<value_id>", "DELETE"),
        ("/users/<user_id>/goals", "GET"), ("/users/<user_id>/goals", "POST"),
        ("/users/<user_id>/goals/<goal_id>", "PATCH"), ("/users/<user_id>/goals/<goal_id>", "DELETE"),
        ("/users/<user_id>/actions", "GET"), ("/users/<user_id>/actions", "POST"),
        ("/users/<user_id>/actions/<action_id>", "PATCH"), ("/users/<user_id>/actions/<action_id>", "DELETE"),
        ("/users/<user_id>/actions/<action_id>/notifications", "PATCH"),
        ("/users/<user_id>/notifications", "GET"), ("/users/<user_id>/report", "GET"),
        ("/default_values", "GET"), ("/ping", "GET"),
    }
    assert expected <= rules


def test_running_main_as_script_serves_all_routes(monkeypatch):
    served = {}
    monkeypatch.setattr(flask.Flask, "run", lambda self, *a, **k: served.setdefault("n", len(list(self.url_map.iter_rules()))))
    monkeypatch.chdir(SRC)
    saved = {k: sys.modules[k] for k in list(sys.modules) if k == "main" or k.split(".")[0] in ("auth", "controller", "util")}
    for k in saved:
        del sys.modules[k]
    try:
        runpy.run_path("main.py", run_name="__main__")
    finally:
        sys.modules.update(saved)
    assert served["n"] > 20


def test_cors_preflight_allowed(client):
    resp = client.options("/users/u1/values", headers={"Origin": "http://localhost:3000",
                                                        "Access-Control-Request-Method": "GET"})
    assert resp.headers.get("Access-Control-Allow-Origin") in ("*", "http://localhost:3000")


def test_get_db_does_not_print_config(app, capsys):
    from db import connection
    app.extensions.pop(connection.EXTENSION_KEY, None)
    with app.app_context(), mock.patch.object(connection, "MongoClient"):
        connection.get_db()
    app.extensions.pop(connection.EXTENSION_KEY, None)
    assert "secret" not in capsys.readouterr().out


def test_get_db_caches_client(app):
    from db import connection
    app.extensions.pop(connection.EXTENSION_KEY, None)
    with app.app_context(), mock.patch.object(connection, "MongoClient") as client_cls:
        first = connection.get_db()
        second = connection.get_db()
    app.extensions.pop(connection.EXTENSION_KEY, None)
    assert first is second
    client_cls.assert_called_once()
    assert client_cls.call_args.args[0] == app.config["mongo_uri"]


def test_secret_key_is_strong():
    assert len(APP.config["secret_key"]) >= 32 and APP.config["secret_key"] != "1234567890"


def test_main_does_not_enable_debug():
    with open(f"{SRC}/main.py") as fh:
        assert "debug=True" not in fh.read()


# ------------------------------------------------------------------- report v2 (I-02.08)

@freeze_time("2024-05-31 12:00:00")
def test_report_v2_payload(client, db, headers):
    from helpers import action_doc
    db.values.insert_many([value_doc(_id="v1", weight=5), value_doc(_id="v2", weight=1, title="Lonely")])
    db.goals.insert_many([goal_doc(_id="g1", value_id="v1", weight=5, deadline=datetime.datetime(2024, 5, 1)),
                          goal_doc(_id="g2", value_id="v1", weight=3)])
    db.actions.insert_one(action_doc(_id="a1", goal_id="g1", value_id="v1", repeat=True, repeat_rule="daily",
                                     start_date=datetime.datetime(2024, 5, 1, 8), end_date=None))
    db.action_logs.insert_many([{"_id": f"l{d}", "user_id": "u1", "action_id": "a1", "goal_id": "g1", "value_id": "v1",
                                 "occurrence_date": f"2024-05-{d:02d}", "status": "done"} for d in range(17, 31)])
    resp = client.get("/users/u1/report", headers=headers)
    assert resp.status_code == 200
    r = body(resp)
    assert set(r) == {"algorithm_version", "metrics", "insights", "inputs_summary"}
    assert r["algorithm_version"] == "2.0" and "values" not in r and "goals" not in r
    assert r["metrics"]["follow_through"] == 14 / 28
    assert r["metrics"]["by_value"]["v2"]["status"] == "none"
    codes = [i["code"] for i in r["insights"]["top"]]
    assert codes[0] in ("GOALS_OVERDUE", "GOALS_NO_ACTIONS") and "GOALS_OVERDUE" in [i["code"] for i in r["insights"]["problems"]]
    assert r["inputs_summary"]["counts"] == {"values": 2, "goals": 2, "actions": 1, "logs": 14}


def test_report_v2_empty_user_and_size(client, db, headers):
    r = body(client.get("/users/u1/report", headers=headers))
    assert r["metrics"]["alignment"] is None and r["insights"] == {"problems": [], "top": [], "wins": []}
    from helpers import action_doc
    db.values.insert_many([value_doc(_id=f"v{i}", title=f"V{i}", weight=1 + i % 5) for i in range(8)])
    db.goals.insert_many([goal_doc(_id=f"g{i}", value_id=f"v{i % 8}", title=f"G{i}") for i in range(30)])
    db.actions.insert_many([action_doc(_id=f"a{i}", goal_id=f"g{i % 30}", value_id=f"v{i % 8}") for i in range(60)])
    resp = client.get("/users/u1/report", headers=headers)
    assert resp.status_code == 200 and len(resp.data) < 20 * 1024


def test_report_requires_auth(client):
    assert client.get("/users/u1/report").status_code == 401
