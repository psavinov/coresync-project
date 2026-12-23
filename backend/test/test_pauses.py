"""Pauses (I-04.30): one action or everything; paused days are never due and never missed."""
import datetime as dt
import importlib

import pytest
from freezegun import freeze_time
from helpers import action_doc, body, goal_doc, value_doc

from notifications import morning
from report.insights import build
from report.occurrences import aggregate, occurrences

D = dt.date
NOW = "2024-05-10 12:00:00"


def _daily(_id="a1", **extra):
    return action_doc(_id=_id, **{"repeat": True, "repeat_rule": "daily", "start_date": dt.datetime(2024, 5, 1, 7),
                                  "end_date": None, **extra})


@pytest.fixture
def plan(db):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    db.actions.insert_many([_daily(), _daily("a2")])


def post(client, headers, path, **json):
    return client.post(f"/users/u1{path}", headers=headers, json=json)


def due(client, headers):
    return sorted(a["_id"] for a in body(client.get("/users/u1/actions/due-today", headers=headers)))


def test_pause_and_resume_one_action(client, db, headers, plan):
    with freeze_time(NOW):
        resp = post(client, headers, "/actions/a1/pause")
        assert resp.status_code == 200 and resp.headers["ETag"] == '"1"'
        assert body(resp)["pauses"] == [{"from": "2024-05-10", "until": None, "source": "action"}]
        assert due(client, headers) == ["a2"]
        assert db.reminder_schedule.count_documents({"_id": "a1"}) == 0
        refused = client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": "2024-05-10", "status": "done"})
        assert refused.get_json()["code"] == "NOT_AN_OCCURRENCE"
    with freeze_time("2024-05-15 12:00:00"):
        assert {m["action_id"] for m in body(client.get("/users/u1/missed-occurrences?days=5", headers=headers))} == {"a2"}
        resumed = body(post(client, headers, "/actions/a1/resume"))
        assert resumed["pauses"] == [{"from": "2024-05-10", "until": "2024-05-15", "source": "action"}]
        assert due(client, headers) == ["a1", "a2"]
        assert db.reminder_schedule.count_documents({"_id": "a1"}) == 1
        missed = body(client.get("/users/u1/missed-occurrences?days=7", headers=headers))
        assert [m["date"] for m in missed if m["action_id"] == "a1"] == ["2024-05-08", "2024-05-09"]   # still not the pause


@freeze_time(NOW)
def test_a_pause_with_an_end_and_changing_it(client, db, headers, plan):
    post(client, headers, "/actions/a1/pause", until="2024-05-20")
    saved = body(post(client, headers, "/actions/a1/pause", until="2024-05-13"))
    assert saved["pauses"] == [{"from": "2024-05-10", "until": "2024-05-13", "source": "action"}]
    assert occurrences(db.actions.find_one({"_id": "a1"}), D(2024, 5, 9), D(2024, 5, 14)) == [
        D(2024, 5, 9), D(2024, 5, 13), D(2024, 5, 14)]
    assert db.reminder_schedule.find_one({"_id": "a1"})["next_fire_at"].date() == D(2024, 5, 13)
    # resumed on the day it began: nothing to remember
    assert body(post(client, headers, "/actions/a1/resume"))["pauses"] == []


@freeze_time(NOW)
@pytest.mark.parametrize("until", ["2024-05-10", "2024-05-01", "soon", 5])
def test_until_is_a_day_after_today(client, headers, plan, until):
    for path in ("/actions/a1/pause", "/pause"):
        resp = post(client, headers, path, until=until)
        assert resp.status_code == 400 and resp.get_json()["code"] == "VALIDATION_ERROR"


@freeze_time(NOW)
def test_a_day_that_is_checked_in_already_keeps_counting(client, db, headers, plan):
    client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": "2024-05-10", "status": "done"})
    assert body(post(client, headers, "/actions/a1/pause"))["pauses"][0]["from"] == "2024-05-11"
    totals = aggregate(list(db.actions.find({"_id": "a1"})), list(db.action_logs.find({})), D(2024, 5, 10), D(2024, 5, 12))
    assert totals["total"] == {"expected": 1, "done": 1, "skipped": 0}


def test_everything_pauses_and_resuming_leaves_single_pauses(client, db, headers, plan):
    db.actions.insert_one(_daily("gone", archived_at=dt.datetime(2024, 5, 2)))
    with freeze_time(NOW):
        post(client, headers, "/actions/a2/pause")
        assert body(post(client, headers, "/pause", until="2024-06-01")) == {"paused": {"from": "2024-05-10", "until": "2024-06-01"}}
        assert db.users.find_one({"_id": "u1"})["paused"] == {"from": "2024-05-10", "until": "2024-06-01"}
        assert due(client, headers) == [] and db.reminder_schedule.count_documents({"_id": "a2"}) == 0
        assert morning.due_count(db, "u1", D(2024, 5, 11)) == 0
        assert "pauses" not in db.actions.find_one({"_id": "gone"})
    with freeze_time("2024-05-12 12:00:00"):
        assert body(post(client, headers, "/pause")) == {"paused": {"from": "2024-05-10"}}      # now without an end
        assert body(post(client, headers, "/resume")) == {"paused": None}
        assert due(client, headers) == ["a1"]                                                    # a2 was paused on its own
        assert "paused" not in db.users.find_one({"_id": "u1"})
        a1 = db.actions.find_one({"_id": "a1"})
        assert a1["pauses"] == [{"from": "2024-05-10", "until": "2024-05-12", "source": "account"}]
        assert occurrences(a1, D(2024, 5, 9), D(2024, 5, 13)) == [D(2024, 5, 9), D(2024, 5, 12), D(2024, 5, 13)]
        assert post(client, headers, "/resume").status_code == 200                               # nothing to resume: fine


@freeze_time(NOW)
def test_one_action_can_be_resumed_while_everything_is_paused(client, headers, plan):
    post(client, headers, "/pause")
    post(client, headers, "/actions/a2/resume")
    assert due(client, headers) == ["a2"]


@freeze_time(NOW)
def test_the_profile_says_everything_is_paused_and_clients_cannot_write_it(client, db, headers, plan):
    client.patch("/users/u1", headers=headers, json={"paused": {"from": "2020-01-01"}, "name": "Ada"})
    assert "paused" not in db.users.find_one({"_id": "u1"})
    post(client, headers, "/pause")
    assert body(client.patch("/users/u1", headers=headers, json={"name": "Ada"}))["paused"]["from"] == "2024-05-10"


def test_only_your_own(client, db, headers, other_user, plan):
    db.actions.insert_one(action_doc("u2", "theirs"))
    assert post(client, headers, "/actions/theirs/pause").status_code == 404
    assert post(client, headers, "/actions/theirs/resume").status_code == 404
    assert client.post("/users/u2/pause", headers=headers).status_code in (403, 404)
    assert client.post("/users/u1/pause").status_code == 401


@freeze_time(NOW)
def test_if_match(client, db, headers, plan):
    stale = client.post("/users/u1/actions/a1/pause", headers={**headers, "If-Match": '"9"'}, json={})
    assert stale.status_code == 412 and "pauses" not in db.actions.find_one({"_id": "a1"})


def test_a_paused_goal_is_not_stale():
    values = [{"_id": "v1", "weight": 3}]
    goals = [{"_id": "g1", "value_id": "v1", "weight": 3, "create_date": dt.datetime(2024, 1, 1), "min": "a", "mid": "b", "max": "c"}]
    codes = lambda actions: {p["code"] for p in build(values, goals, actions, [], D(2024, 5, 10))["problems"]}  # noqa: E731
    assert "GOALS_STALE" in codes([_daily()])
    paused = codes([_daily(pauses=[{"from": "2024-04-01"}])])
    assert not paused & {"GOALS_STALE", "GOALS_NO_ACTIONS", "ACTION_NEVER_DONE"}


@freeze_time(NOW)
def test_migration_turns_stopped_reminders_into_pauses(db):
    m = importlib.import_module("migrations.versions.0070_stopped_reminders_to_pauses")
    db.users.insert_one({"_id": "u7", "timezone": "Europe/Madrid"})
    db.actions.insert_many([{**_daily(i), "user_id": "u7"} for i in ("stopped", "logged", "hidden", "over")])
    skip = lambda i, mode, expires: {"_id": f"s-{i}", "user_id": "u7", "action_id": i, "mode": mode,  # noqa: E731
                                     "expire_at": expires, "last_modified_date": dt.datetime(2024, 5, 4, 22, 30)}
    later = dt.datetime(2099, 1, 1)
    db.reminder_skips.insert_many([skip("stopped", 2, later), skip("logged", 2, later), skip("hidden", 1, later),
                                   skip("over", 2, dt.datetime(2024, 5, 9)), skip("deleted", 2, later)])
    db.action_logs.insert_one({"_id": "l", "user_id": "u7", "action_id": "logged", "occurrence_date": "2024-05-07", "status": "done"})
    for _ in range(2):
        m.up(db)
        pauses = {a["_id"]: a.get("pauses") for a in db.actions.find({})}
        assert pauses == {"stopped": [{"from": "2024-05-05", "source": "action"}],         # 00:30 in Madrid
                          "logged": [{"from": "2024-05-08", "source": "action"}], "hidden": None, "over": None}
        assert not {s["_id"] for s in db.reminder_skips.find({})} & {"s-stopped", "s-logged", "s-deleted"}
        assert db.reminder_skips.count_documents({"_id": "s-hidden"}) == 1        # "hide for today" stays
