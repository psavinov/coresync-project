"""What-if (RP-04): simulate == the engine on edited inputs; best moves; the simulate endpoint is read-only."""
import datetime as dt
import json

import pytest
from hypothesis import given, settings, strategies as st

from helpers import action_doc, body, goal_doc, value_doc
from report import engine, whatif

TODAY = dt.date(2026, 6, 28)


def inputs():
    values = [value_doc(_id="v1", title="Health", weight=5), value_doc(_id="v2", title="Career", weight=2),
              value_doc(_id="v3", title="Friends", weight=3)]
    goals = [goal_doc(_id="g1", value_id="v1", weight=5), goal_doc(_id="g1b", value_id="v1", weight=2),
             goal_doc(_id="g2", value_id="v2"), goal_doc(_id="g3", value_id="v3", weight=4)]
    daily = dict(repeat=True, repeat_rule="daily", start_date=dt.datetime(2026, 5, 1, 8), end_date=None)
    actions = [action_doc(_id="a1", goal_id="g1", value_id="v1", summary="Walk", repeat=True, repeat_rule="weekly",
                          start_date=dt.datetime(2026, 5, 1, 8), end_date=None),
               action_doc(_id="a2", goal_id="g2", value_id="v2", summary="Emails", **daily),
               action_doc(_id="a3", goal_id="g2", value_id="v2", summary="Reading", **daily),
               action_doc(_id="a4", goal_id="g3", value_id="v3", summary="Call", repeat=True, repeat_rule="weekly",
                          start_date=dt.datetime(2026, 5, 2, 8), end_date=None)]
    logs = [{"action_id": "a2", "occurrence_date": (TODAY - dt.timedelta(days=d)).isoformat(), "status": "done"}
            for d in range(20)]
    return values, goals, actions, logs


def edited(base, changes):
    """The same changes applied to real inputs, for engine.compute."""
    values = [dict(v) for v in base.values]
    paused = {c.get("action_id") for c in changes}
    yesterday = dt.datetime.combine(TODAY - dt.timedelta(days=1), dt.time(23, 59))
    actions = [{**a, "end_date": yesterday} if a["_id"] in paused else a for a in base.actions]
    for n, c in enumerate(changes):
        if c["type"] == "set_value_weight":
            next(v for v in values if v["_id"] == c["value_id"])["weight"] = c["weight"]
        elif c["type"] == "add_weekly_action" and base.weekly_action(c["value_id"], n):
            actions.append(base.weekly_action(c["value_id"], n))
    return values, base.goals, actions


change = st.one_of(
    st.builds(lambda v, w: {"type": "set_value_weight", "value_id": v, "weight": w},
              st.sampled_from(["v1", "v2", "v3"]), st.integers(1, 5)),
    st.builds(lambda v: {"type": "add_weekly_action", "value_id": v}, st.sampled_from(["v1", "v2", "v3"])),
    st.builds(lambda a: {"type": "pause_action", "action_id": a}, st.sampled_from(["a1", "a2", "a3", "a4"])))


@settings(max_examples=80, deadline=None)
@given(st.lists(change, max_size=6))
def test_simulate_equals_the_engine_on_edited_inputs(changes):
    values, goals, actions, logs = inputs()
    base = whatif.Base(values, goals, actions, logs, TODAY)
    sim = base.simulate(changes)
    real = engine.compute(*edited(base, changes), logs, TODAY)
    assert sim["alignment"] == real["alignment"]
    for vid, row in real["by_value"].items():
        assert sim["by_value"][vid]["status"] == row["status"]
        assert abs(sim["by_value"][vid]["effort"] - row["effort"]) < 1e-9
        assert sim["by_value"][vid]["points_lost"] == row["points_lost"]


def test_no_changes_is_the_report():
    values, goals, actions, logs = inputs()
    base = whatif.Base(values, goals, actions, logs, TODAY)
    assert base.current["alignment"] == engine.compute(values, goals, actions, logs, TODAY)["alignment"]


def test_moves_add_for_under_pause_for_over_one_per_value_ranked():
    values, goals, actions, logs = inputs()
    base = whatif.Base(values, goals, actions, logs, TODAY)
    found = whatif.moves(base)
    assert 1 <= len(found) <= 3 and len({m["value_id"] for m in found}) == len(found)
    assert all(m["to"] - m["from"] >= 2 for m in found)
    assert [m["to"] - m["from"] for m in found] == sorted((m["to"] - m["from"] for m in found), reverse=True)
    health = next(m for m in found if m["value_id"] == "v1")
    assert health["code"] == "MOVE_ADD_WEEKLY_ACTION" and health["goal_id"] == "g1"      # most important open goal
    career = next(m for m in found if m["value_id"] == "v2")
    assert career["code"] == "MOVE_PAUSE_ACTION" and career["action_id"] in ("a2", "a3") and career["title"]
    # following a move gives the number it promised
    after = engine.compute(*edited(base, [{"type": "add_weekly_action", "value_id": "v1"}]), logs, TODAY)
    assert after["alignment"] == health["to"]


def test_no_moves_without_a_score_or_when_nothing_helps():
    assert whatif.moves(whatif.Base([], [], [], [], TODAY)) == []
    values = [value_doc(_id="v1", weight=3)]
    goals = [goal_doc(_id="g1", value_id="v1")]
    assert whatif.moves(whatif.Base(values, goals, [], [], TODAY)) == []                 # one value: already 100


@pytest.mark.parametrize("changes,field", [
    ("nope", "changes"),
    ([{"type": "set_value_weight", "value_id": "v1", "weight": 1}] * 11, "changes"),
    ([{"type": "drop_table"}], "changes[0].type"),
    ([{"type": "set_value_weight", "value_id": "theirs", "weight": 3}], "changes[0].value_id"),
    ([{"type": "set_value_weight", "value_id": "v1", "weight": 6}], "changes[0].weight"),
    ([{"type": "set_value_weight", "value_id": "v1", "weight": True}], "changes[0].weight"),
    ([{"type": "pause_action", "action_id": "theirs"}], "changes[0].action_id"),
    (["x"], "changes[0].type"),
])
def test_validation(changes, field):
    clean, problems = whatif.validate(changes, {"v1"}, {"a1"})
    assert clean is None and problems[0]["field"] == field


def test_validation_keeps_only_known_keys():
    clean, problems = whatif.validate([{"type": "add_weekly_action", "value_id": "v1", "$set": {"x": 1}}], {"v1"}, set())
    assert problems is None and clean == [{"type": "add_weekly_action", "value_id": "v1"}]


def seed(db):
    values, goals, actions, logs = inputs()
    db.values.insert_many(values)
    db.goals.insert_many(goals)
    db.actions.insert_many(actions)
    db.action_logs.insert_many([{**log, "_id": f"l{i}", "user_id": "u1"} for i, log in enumerate(logs)])
    db.values.insert_one(value_doc(user_id="u2", _id="vx"))


def snapshot(db):
    return {name: sorted(json.dumps(d, sort_keys=True, default=str) for d in db[name].find())
            for name in db.list_collection_names() if name not in ("rate_limits", "analytics_events")}


def test_endpoint_simulates_without_writing(client, db, headers):
    from freezegun import freeze_time
    seed(db)
    with freeze_time("2026-06-28 12:00:00"):
        report = body(client.get("/users/u1/report", headers=headers))
        before = snapshot(db)
        resp = client.post("/users/u1/report/simulate", headers=headers,
                           json={"changes": [{"type": "set_value_weight", "value_id": "v2", "weight": 1},
                                             {"type": "add_weekly_action", "value_id": "v1"}]})
        assert resp.status_code == 200
        out = body(resp)
        assert out["current"] == report["metrics"]["alignment"] and out["alignment"] != out["current"]
        assert set(out["by_value"]["v1"]) >= {"importance", "effort", "status", "points_lost", "direction"}
        assert body(client.post("/users/u1/report/simulate", headers=headers, json={"changes": []}))["alignment"] == out["current"]
        assert snapshot(db) == before                                         # nothing written
        assert report["moves"] and report["moves"][0]["from"] == report["metrics"]["alignment"]
        bad = client.post("/users/u1/report/simulate", headers=headers,
                          json={"changes": [{"type": "set_value_weight", "value_id": "vx", "weight": 2}]})
        assert bad.status_code == 400 and body(bad)["code"] == "VALIDATION_ERROR"      # someone else's value
        assert client.post("/users/u2/report/simulate", headers=headers, json={"changes": []}).status_code == 403
        assert client.post("/users/u1/report/simulate", headers=headers, data="x").status_code == 400
        big = client.post("/users/u1/report/simulate", headers=headers, data="{" + " " * 5000 + "}",
                          content_type="application/json")
        assert big.status_code == 413


def test_endpoint_follows_the_plan_feature(client, db, headers):
    from conftest import set_feature
    set_feature(db, "free", "reports.simulator", {"enabled": False})
    resp = client.post("/users/u1/report/simulate", headers=headers, json={"changes": []})
    assert resp.status_code == 403 and body(resp)["code"] == "FEATURE_NOT_AVAILABLE"


def test_endpoint_follows_its_rollout_flag(client, db, headers):
    """RI-002: free and paid get it; the `report_simulator` flag turns it off (404)."""
    assert client.post("/users/u1/report/simulate", headers=headers, json={"changes": []}).status_code == 200
    db.flags.update_one({"_id": "report_simulator"}, {"$set": {"enabled": False}})
    from flags.service import bump_version
    bump_version(db)
    assert client.post("/users/u1/report/simulate", headers=headers, json={"changes": []}).status_code == 404
