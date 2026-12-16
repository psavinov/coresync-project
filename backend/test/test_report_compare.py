"""Compare two snapshots (I-02.19) and explain the score change (I-02.24)."""
import datetime as dt

from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc
from report import store
import pytest
from conftest import default_role


@pytest.fixture(autouse=True)
def paid_plan(db):
    """These tests cover the feature itself; the plan gate (I-07.14) is tested in test_rbac_wiring.py."""
    default_role(db, "premium")


def seed(db):
    db.values.insert_many([value_doc(_id="v1", title="Health", weight=5), value_doc(_id="v2", title="Family", weight=1)])
    db.goals.insert_many([goal_doc(_id="g1", value_id="v1", min="", mid="", max=""), goal_doc(_id="g2", value_id="v2")])
    db.actions.insert_one(action_doc(_id="a2", goal_id="g2", value_id="v2", repeat=True, repeat_rule="daily",
                                     start_date=dt.datetime(2026, 5, 1, 8), end_date=None))


def test_diff_and_explanation_for_fixture_snapshots(client, db, headers):
    seed(db)
    with freeze_time("2026-05-24 18:00:00"):
        a = store.create_snapshot(db, "u1", dt.date(2026, 5, 24))
    with freeze_time("2026-05-27 10:00:00"):                               # changes in between, via the API
        client.patch("/users/u1/goals/g1", headers=headers, json={"min": "Walk", "mid": "Run 5k"})
        client.patch("/users/u1/goals/g2", headers=headers, json={"achieved": True})
        client.patch("/users/u1/values/v2", headers=headers, json={"weight": 4})
        db.values.insert_one(value_doc(_id="v3", title="Fun", weight=2))
        db.goals.insert_one(goal_doc(_id="g3", value_id="v1"))
        db.actions.insert_one(action_doc(_id="a1", goal_id="g1", value_id="v1", repeat=True, repeat_rule="daily",
                                         start_date=dt.datetime(2026, 5, 20, 8), end_date=None))
        db.action_logs.insert_many([{"_id": f"l{d}", "user_id": "u1", "action_id": "a1",
                                     "occurrence_date": f"2026-05-{d}", "status": "done"} for d in (25, 26, 27, 28, 29)])
    with freeze_time("2026-05-31 18:00:00"):
        b = store.create_snapshot(db, "u1", dt.date(2026, 5, 31))

    d = body(client.get(f"/users/u1/reports/compare?a={b['_id']}&b={a['_id']}", headers=headers))   # any order
    assert d["a"]["id"] == a["_id"] and d["b"]["id"] == b["_id"] and d["same_algorithm"] is True
    assert d["values_added"] == [{"id": "v3", "title": "Fun"}] and d["values_removed"] == []
    assert d["goals_added"] == ["g3"] and d["goals_removed"] == [] and d["goals_achieved"] == ["g2"]
    assert d["goals_with_new_targets"] == ["g1"]
    assert d["alignment"]["delta"] == d["alignment"]["to"] - d["alignment"]["from"]
    assert d["check_ins_done"] == {"from": 0, "to": 5}
    assert {c["value_id"] for c in d["status_changes"]} <= {"v1", "v2"}
    assert d["by_value"]["v2"]["importance"] > 0                            # 1 → 4 out of the total
    # RP-01: before → after per value with titles; an added value has no "before"
    v2 = d["by_value"]["v2"]
    assert v2["title"] == "Family" and v2["before"]["importance"] < v2["after"]["importance"]
    assert set(v2["before"]) == {"importance", "effort", "status"}
    assert d["by_value"]["v3"]["before"] is None and d["by_value"]["v3"]["after"]["importance"] > 0
    assert d["by_value"]["v3"]["importance"] is None and d["by_value"]["v3"]["title"] == "Fun"
    assert d["goal_titles"] == {"g1": "Goal", "g2": "Goal", "g3": "Goal"}

    why = body(client.get("/users/u1/reports/why", headers=headers))
    assert why["a"] == a["_id"] and why["b"] == b["_id"]
    codes = {r["code"]: r["params"] for r in why["reasons"]}
    assert codes["SCORE_CHANGED"]["delta"] == d["alignment"]["delta"]
    assert codes["TARGETS_ADDED"] == {"count": 1} and codes["GOALS_ACHIEVED"] == {"count": 1}
    assert codes["CHECK_INS_DONE"] == {"count": 5, "days": 28} and codes["IMPORTANCE_CHANGED"] == {"count": 1}
    assert codes["GOALS_ADDED"] == {"count": 1} and codes["VALUES_ADDED"] == {"count": 1}


def test_compare_errors_and_why_without_history(client, db, headers, other_user):
    with freeze_time("2026-05-24 18:00:00"):
        a = store.create_snapshot(db, "u1", dt.date(2026, 5, 24))
        theirs = store.create_snapshot(db, "u2", dt.date(2026, 5, 24))
    assert client.get(f"/users/u1/reports/compare?a={a['_id']}&b={theirs['_id']}", headers=headers).status_code == 404
    assert client.get("/users/u1/reports/compare", headers=headers).status_code == 404
    assert body(client.get("/users/u1/reports/why", headers=headers)) == {"reasons": [], "a": None, "b": None}
