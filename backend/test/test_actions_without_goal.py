"""I-04.32: everyday actions, planned right under a value without a goal."""
import datetime as dt

import pytest
from helpers import action_doc, body, goal_doc, items, value_doc

from report import engine, insights, whatif
from util.archive import purge_archived
from util.consistency import run_checks

NEW = {"value_id": "v1", "summary": "Take a walk", "type": "min", "repeat": True, "repeat_rule": "daily",
       "start_date": "2026-05-04T18:00:00"}
TODAY = dt.date(2026, 5, 20)


@pytest.fixture
def value(db):
    db.values.insert_many([value_doc(), value_doc(_id="theirs", user_id="u2")])


def test_a_user_with_values_and_no_goals_plans_and_checks_in(client, db, headers, value):
    created = body(client.post("/users/u1/actions", headers=headers, json=NEW))
    assert (created["goal_id"], created["value_id"]) == (None, "v1")
    day = dt.datetime.now(dt.timezone.utc).date().isoformat()
    assert client.post(f"/users/u1/actions/{created['_id']}/logs", headers=headers, json={"date": day, "status": "done"}).status_code in (200, 201)
    [log] = db.action_logs.find()
    assert (log["goal_id"], log["value_id"]) == (None, "v1")
    [event] = db.events.find({"name": "action_created"})
    assert "goal_id" not in event["props"]


def test_without_a_goal_the_value_is_required_and_must_be_the_users_own(client, db, headers, value):
    assert client.post("/users/u1/actions", headers=headers, json={**NEW, "value_id": None}).status_code == 400
    assert client.post("/users/u1/actions", headers=headers, json={**NEW, "value_id": {"$ne": 1}}).status_code == 400
    assert client.post("/users/u1/actions", headers=headers, json={**NEW, "value_id": "theirs"}).status_code == 404
    db.values.update_one({"_id": "v1"}, {"$set": {"archived_at": dt.datetime(2026, 5, 1)}})
    assert client.post("/users/u1/actions", headers=headers, json=NEW).status_code == 404
    assert db.actions.count_documents({}) == 0


def test_the_value_takes_its_everyday_actions_along(client, db, headers, value):
    action_id = body(client.post("/users/u1/actions", headers=headers, json=NEW))["_id"]
    listed = lambda: [a["_id"] for a in items(client.get("/users/u1/actions", headers=headers))]   # noqa: E731
    client.post("/users/u1/values/v1/archive", headers=headers)
    assert listed() == []
    assert client.post(f"/users/u1/actions/{action_id}/restore", headers=headers).status_code == 409
    client.post("/users/u1/values/v1/restore", headers=headers)
    assert listed() == [action_id]
    client.post(f"/users/u1/actions/{action_id}/archive", headers=headers)
    assert client.post(f"/users/u1/actions/{action_id}/restore", headers=headers).status_code == 200
    assert listed() == [action_id]
    assert "actions.goal_id" not in run_checks(db)
    client.post("/users/u1/values/v1/archive", headers=headers)
    assert purge_archived(db, dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(days=31))["actions"] == 1


def _plan():
    values = [value_doc(weight=3), value_doc(_id="v2", weight=3)]
    everyday = action_doc(_id="e1", goal_id=None, value_id="v1", repeat=True, repeat_rule="daily",
                          start_date=dt.datetime(2026, 4, 1, 8), end_date=None)
    return values, everyday


def test_the_report_counts_them_like_a_neutral_goals_actions():
    values, everyday = _plan()
    neutral = {**everyday, "goal_id": "g1"}
    goal = goal_doc(value_id="v1", weight=3)
    direct = engine.compute(values, [], [everyday], [], TODAY)
    under_goal = engine.compute(values, [goal], [neutral], [], TODAY)
    assert direct["alignment"] == under_goal["alignment"] == 50
    assert direct["by_value"]["v1"]["effort"] == 1.0
    assert (direct["by_value"]["v1"]["status"], direct["by_value"]["v2"]["status"]) == ("over_invested", "none")


def test_insights_and_moves():
    values, everyday = _plan()
    found = insights.build(values, [], [everyday], [], TODAY)
    by_code = {i["code"]: i for i in found["problems"]}
    assert by_code["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v2"]                    # v1 has a plan without a goal
    assert by_code["ACTION_NEVER_DONE"]["params"]["first"]["goal_id"] is None
    other = {**everyday, "_id": "e2", "value_id": "v2", "repeat_rule": "weekly"}
    base = whatif.Base(values, [], [everyday, other], [], TODAY)
    moves = {m["code"]: m for m in whatif.moves(base)}
    assert (moves["MOVE_ADD_WEEKLY_ACTION"]["value_id"], moves["MOVE_ADD_WEEKLY_ACTION"]["goal_id"]) == ("v2", None)
    after = whatif.Base(values, [], [everyday], [], TODAY).simulate([{"type": "add_weekly_action", "value_id": "v2"}])
    assert after["by_value"]["v2"]["status"] == "needs_attention"                     # it has something planned now


def test_quick_add_suggests_the_value_when_no_goal_fits(client, db, headers):
    db.values.insert_many([value_doc(title="Family dinners"), value_doc(_id="v2", title="Health")])
    out = client.post("/users/u1/ai/quick-add", headers=headers, json={"text": "Cook family dinners every Sunday"}).get_json()["output"]
    assert (out["goal_id"], out["goal_choices"], out["value_id"]) == (None, [], "v1")
