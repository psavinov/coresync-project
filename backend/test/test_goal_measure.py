"""I-04.33: goals counted in numbers; check-ins add up to the target levels."""
import datetime as dt

import pytest
from helpers import action_doc, body, goal_doc, value_doc

from report import insights, store
from util.goal_measure import reached

RUNS = {"unit": "runs", "min": 5, "mid": 20, "max": 40}
START = dt.date.today() - dt.timedelta(days=30)


@pytest.fixture
def goal(db):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc(measure=RUNS))
    db.actions.insert_one(action_doc(repeat=True, repeat_rule="daily", start_date=dt.datetime.combine(START, dt.time(8)), end_date=None))


def _progress(client, headers):
    return body(client.get("/users/u1/goal-progress", headers=headers))["goals"]


def _check_in(client, headers, offset, status="done"):
    day = (START + dt.timedelta(days=offset)).isoformat()
    assert client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": day, "status": status}).status_code in (200, 201)


def test_twelve_done_check_ins_of_a_twenty_run_goal(client, db, headers, goal):
    assert _progress(client, headers) == {"g1": {"total": 0, "reached": None}}
    for offset in range(12):
        _check_in(client, headers, offset)
    _check_in(client, headers, 12, "skipped")
    assert _progress(client, headers) == {"g1": {"total": 12, "reached": "min"}}
    client.delete(f"/users/u1/actions/a1/logs/{START.isoformat()}", headers=headers)
    assert _progress(client, headers)["g1"]["total"] == 11


def test_a_new_amount_counts_from_the_next_check_in(client, headers, db, goal):
    _check_in(client, headers, 0)
    assert client.patch("/users/u1/actions/a1", headers=headers, json={"progress_amount": 7.5}).status_code == 200
    _check_in(client, headers, 1)
    _check_in(client, headers, 0)                                    # checked in again (e.g. a note): still what it was
    assert _progress(client, headers)["g1"] == {"total": 8.5, "reached": "min"}
    db.action_logs.update_many({}, {"$unset": {"amount": ""}})                    # from before I-04.33
    assert _progress(client, headers)["g1"]["total"] == 2


def test_only_the_users_own_open_measured_goals(client, db, headers, goal):
    db.goals.insert_many([goal_doc(_id="g2"), goal_doc(_id="g3", measure=RUNS, archived_at=dt.datetime(2026, 5, 1)),
                          goal_doc(_id="theirs", user_id="u2", measure=RUNS)])
    db.action_logs.insert_one({"_id": "l", "user_id": "u2", "goal_id": "g1", "action_id": "x", "occurrence_date": "2026-05-05",
                               "status": "done", "amount": 100})
    assert _progress(client, headers) == {"g1": {"total": 0, "reached": None}}
    assert client.get("/users/u2/goal-progress", headers=headers).status_code in (401, 403, 404)


@pytest.mark.parametrize("measure, ok", [
    (RUNS, True), ({"unit": "km", "mid": 42.2}, True), (None, True),
    ({"unit": "km"}, False), ({"unit": " ", "min": 1}, False), ({"min": 1}, False), ({"unit": "km", "min": 5, "max": 5}, False),
    ({"unit": "km", "min": 0}, False), ({"unit": "km", "min": -1}, False), ({"unit": "k\u0000m", "min": 1}, False),
])
def test_measure_is_validated(client, db, headers, goal, measure, ok):
    resp = client.patch("/users/u1/goals/g1", headers=headers, json={"measure": measure})
    assert resp.status_code == (200 if ok else 400)
    resp = client.post("/users/u1/goals", headers=headers, json={"value_id": "v1", "title": "New", "weight": 3, "measure": measure})
    assert resp.status_code == (200 if ok else 400)


@pytest.mark.parametrize("amount", [0, -1, "x", None, 1e9])
def test_amount_is_validated(client, db, headers, goal, amount):
    assert client.patch("/users/u1/actions/a1", headers=headers, json={"progress_amount": amount}).status_code == 400


def test_level_from_a_partial_measure():
    assert reached({"mid": 10}, 9) is None and reached({"mid": 10}, 10) == "mid"
    assert reached({"min": 1, "max": 3}, 2) == "min" and reached({"min": 1, "max": 3}, 3) == "max"


def test_numbers_count_as_targets_in_the_report_and_its_snapshots():
    numbers_only = goal_doc(min=None, mid=None, max=None, measure=RUNS)
    today = dt.date(2026, 5, 20)
    codes = [i["code"] for i in insights.build([value_doc()], [numbers_only], [], [], today)["problems"]]
    assert "GOALS_WITHOUT_TARGETS" not in codes
    stored = store.compact([value_doc()], [numbers_only], [], [], today)
    assert "measure" not in stored["goals"][0] and stored["goals"][0]["has_mid"] is True
