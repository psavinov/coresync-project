"""SI-022: deleting a goal or value removes its actions with their reminder skips and schedule rows, this user only."""
import datetime

import pytest

from helpers import action_doc, goal_doc, value_doc
from util import reminder_schedule, reminder_skips

LATER = datetime.datetime(2999, 1, 1)


def _seed(db, field, parent_id):
    db.actions.insert_many([
        action_doc(_id="a1", **{field: parent_id}),
        action_doc(_id="a2", **{field: parent_id}),
        action_doc(_id="keep", goal_id="g-other", value_id="v-other"),
        action_doc(user_id="u2", _id="theirs", **{field: parent_id}),
    ])
    skips = reminder_skips.collection(db)
    sched = db[reminder_schedule.COLLECTION]
    for action_id, user_id in (("a1", "u1"), ("a2", "u1"), ("keep", "u1"), ("theirs", "u2")):
        skips.insert_one({"action_id": action_id, "user_id": user_id, "expire_at": LATER})
        sched.insert_one({"_id": action_id, "action_id": action_id, "user_id": user_id, "next_fire_at": LATER})
    # Another user's skip on a deleted action id stays: the cascade filters skips by user.
    skips.insert_one({"action_id": "a1", "user_id": "u2", "expire_at": LATER})


def _left(db):
    return (sorted(a["_id"] for a in db.actions.find()),
            sorted((s["action_id"], s["user_id"]) for s in reminder_skips.collection(db).find()),
            sorted(r["_id"] for r in db[reminder_schedule.COLLECTION].find()))


EXPECTED = (["keep", "theirs"],
            [("a1", "u2"), ("keep", "u1"), ("theirs", "u2")],
            ["keep", "theirs"])


@pytest.mark.parametrize("kind", ["goal", "value"])
def test_delete_cascades_to_actions_skips_and_schedule(client, db, headers, kind):
    if kind == "goal":
        db.goals.insert_one(goal_doc())
        _seed(db, "goal_id", "g1")
        res = client.delete("/users/u1/goals/g1", headers=headers)
    else:
        db.values.insert_one(value_doc())
        _seed(db, "value_id", "v1")
        res = client.delete("/users/u1/values/v1", headers=headers)
    assert res.status_code == 200
    assert _left(db) == EXPECTED


@pytest.mark.parametrize("kind", ["goal", "value"])
def test_delete_without_actions_touches_nothing_else(client, db, headers, kind):
    db.actions.insert_one(action_doc(_id="keep", goal_id="g-other", value_id="v-other"))
    reminder_skips.collection(db).insert_one({"action_id": "keep", "user_id": "u1", "expire_at": LATER})
    db[reminder_schedule.COLLECTION].insert_one({"_id": "keep", "action_id": "keep", "user_id": "u1"})
    if kind == "goal":
        db.goals.insert_one(goal_doc())
        client.delete("/users/u1/goals/g1", headers=headers)
    else:
        db.values.insert_one(value_doc())
        client.delete("/users/u1/values/v1", headers=headers)
    assert _left(db) == (["keep"], [("keep", "u1")], ["keep"])
