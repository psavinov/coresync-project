import datetime

from helpers import body, goal_doc, value_doc, items

NEW_GOAL = {"value_id": "v1", "title": "Run a marathon", "weight": 4,
            "min": "10k", "mid": "half", "max": "full", "deadline": "2030-01-01T00:00:00"}


def full_update(**overrides):
    data = {"title": "Goal", "weight": 3, "min": "a", "mid": "b", "max": "c",
            "achieved": False, "update_children": False}
    data.update(overrides)
    return data


def test_create_goal(client, db, headers):
    db.values.insert_one(value_doc())
    data = body(client.post("/users/u1/goals", headers=headers, json=dict(NEW_GOAL)))
    stored = db.goals.find_one({"_id": data["_id"]})
    assert stored["user_id"] == "u1"
    assert stored["deadline"] == datetime.datetime(2030, 1, 1)
    assert data["deadline"] == "2030-01-01T00:00:00"


def test_create_child_goal(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    data = body(client.post("/users/u1/goals", headers=headers, json={**NEW_GOAL, "parent_goal_id": "g1"}))
    assert db.goals.find_one({"_id": data["_id"]})["parent_goal_id"] == "g1"


def test_create_goal_with_foreign_value_rejected(client, db, headers, other_user):
    db.values.insert_one(value_doc("u2", "v9"))
    assert client.post("/users/u1/goals", headers=headers, json={**NEW_GOAL, "value_id": "v9"}).status_code in (400, 404)


def test_get_goals(client, db, headers, other_user):
    db.goals.insert_many([goal_doc(), goal_doc("u2", "g2")])
    data = items(client.get("/users/u1/goals", headers=headers))
    assert [g["_id"] for g in data] == ["g1"]


def test_get_goals_empty(client, headers):
    assert items(client.get("/users/u1/goals", headers=headers)) == []


def test_update_goal_full_payload(client, db, headers):
    db.goals.insert_one(goal_doc())
    resp = client.patch("/users/u1/goals/g1", headers=headers,
                        json=full_update(title="New", deadline="2031-02-03T00:00:00"))
    assert resp.status_code == 200
    stored = db.goals.find_one({"_id": "g1"})
    assert stored["title"] == "New"
    assert stored["deadline"] == datetime.datetime(2031, 2, 3)


def test_update_goal_with_null_deadline_clears_it(client, db, headers):
    """The FE editor sends `deadline: null` when 'Set deadline' is switched off."""
    db.goals.insert_one(goal_doc(deadline=datetime.datetime(2030, 1, 1)))
    client.patch("/users/u1/goals/g1", headers=headers, json=full_update(deadline=None))
    assert db.goals.find_one({"_id": "g1"})["deadline"] is None


def test_update_goal_without_deadline_key_keeps_it(client, db, headers):
    db.goals.insert_one(goal_doc(deadline=datetime.datetime(2030, 1, 1)))
    client.patch("/users/u1/goals/g1", headers=headers, json=full_update())
    assert db.goals.find_one({"_id": "g1"})["deadline"] == datetime.datetime(2030, 1, 1)


def test_update_goal_without_update_children_flag(client, db, headers):
    db.goals.insert_one(goal_doc())
    payload = full_update()
    del payload["update_children"]
    assert client.patch("/users/u1/goals/g1", headers=headers, json=payload).status_code == 200


def test_toggle_achieved_keeps_deadline_and_targets(client, db, headers):
    db.goals.insert_one(goal_doc(deadline=datetime.datetime(2030, 1, 1)))
    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True, "update_children": False})
    stored = db.goals.find_one({"_id": "g1"})
    assert stored["achieved"] is True
    assert stored["deadline"] == datetime.datetime(2030, 1, 1)


def test_partial_update_does_not_reset_achieved(client, db, headers):
    db.goals.insert_one(goal_doc(achieved=True, deadline=None))
    client.patch("/users/u1/goals/g1", headers=headers, json={"weight": 5, "update_children": False})
    assert db.goals.find_one({"_id": "g1"})["achieved"] is True


def test_update_children_propagates_achieved_recursively(client, db, headers):
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1"),
                          goal_doc(_id="g3", parent_goal_id="g2"), goal_doc(_id="g4")])
    client.patch("/users/u1/goals/g1", headers=headers, json=full_update(achieved=True, update_children=True))
    achieved = {g["_id"]: g["achieved"] for g in db.goals.find()}
    assert achieved == {"g1": True, "g2": True, "g3": True, "g4": False}


def test_update_children_only_propagates_achieved(client, db, headers):
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1", title="Child", weight=1)])
    client.patch("/users/u1/goals/g1", headers=headers,
                 json=full_update(title="Parent", weight=5, achieved=True, update_children=True))
    child = db.goals.find_one({"_id": "g2"})
    assert child["title"] == "Child" and child["weight"] == 1


def test_update_missing_goal_404(client, headers):
    assert client.patch("/users/u1/goals/nope", headers=headers, json=full_update()).status_code == 404


def test_delete_goal(client, db, headers):
    db.goals.insert_one(goal_doc())
    assert client.delete("/users/u1/goals/g1", headers=headers).status_code == 200
    assert db.goals.count_documents({}) == 0


def test_delete_goal_with_children_rejected(client, db, headers):
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1")])
    assert client.delete("/users/u1/goals/g1", headers=headers).status_code == 400


def test_delete_missing_goal_404(client, headers):
    assert client.delete("/users/u1/goals/nope", headers=headers).status_code == 404


def test_delete_goal_removes_its_actions(client, db, headers):
    from helpers import action_doc
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc())
    client.delete("/users/u1/goals/g1", headers=headers)
    assert db.actions.count_documents({"goal_id": "g1"}) == 0
