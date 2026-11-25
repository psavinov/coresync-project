import datetime
import runpy
import sys
from unittest import mock

from freezegun import freeze_time

import flask
from conftest import APP, SRC
from helpers import body, goal_doc, value_doc


# ---------------------------------------------------------------------- report

@freeze_time("2024-05-10")
def test_report_full(client, db, headers):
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
    r = body(resp)
    assert r["values_without_goals"] == ["v2"]
    assert r["expired_goals"] == ["g1"]
    assert r["goals_without_min"] == ["g2"] and r["goals_without_mid"] == ["g2"] and r["goals_without_max"] == ["g2"]
    assert r["values_coefficients"] == {"v1": 1.0}
    assert r["many_high_priority_goals"] is False      # 1 of 2 is not "more than half"
    assert r["many_low_priority_values"] is False      # 1 of 2 < 70%
    assert r["many_low_priority_goals"] is False
    assert r["values_with_too_many_goals"] == []
    assert {v["_id"] for v in r["values"]} == {"v1", "v2"}


def test_report_empty_user(client, headers):
    r = body(client.get("/users/u1/report", headers=headers))
    assert r["values"] == [] and r["values_coefficients"] == {}
    assert r["many_high_priority_goals"] is False


def test_report_priority_flags(client, db, headers):
    db.values.insert_many([value_doc(_id=f"v{i}", weight=1) for i in range(4)])
    db.goals.insert_many([goal_doc(_id=f"g{i}", value_id="v0", weight=5) for i in range(3)])
    r = body(client.get("/users/u1/report", headers=headers))
    assert r["many_high_priority_goals"] is True
    assert r["many_low_priority_values"] is True


def test_report_with_goal_missing_targets(client, db, headers):
    db.values.insert_one(value_doc())
    goal = goal_doc()
    for key in ("min", "mid", "max"):
        goal.pop(key)
    db.goals.insert_one(goal)
    assert client.get("/users/u1/report", headers=headers).status_code == 200


@freeze_time("2024-05-10")
def test_report_too_many_lifetime_goals_ignores_deadlined(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(_id=f"g{i}", deadline=datetime.datetime(2030, 1, 1)) for i in range(6)])
    assert body(client.get("/users/u1/report", headers=headers))["values_with_too_many_goals"] == []


def test_report_too_many_lifetime_goals(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(_id=f"g{i}") for i in range(6)])
    assert body(client.get("/users/u1/report", headers=headers))["values_with_too_many_goals"] == ["v1"]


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
