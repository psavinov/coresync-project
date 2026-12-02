"""B-027: ids taken from JSON bodies are plain strings before they reach a Mongo filter."""
import pytest

from helpers import body, goal_doc, value_doc

NEW_GOAL = {"title": "Run", "weight": 3, "min": "a", "mid": "b", "max": "c"}
OPERATOR = {"$ne": None}


@pytest.fixture
def filters(db, monkeypatch):
    """Every `_id` the goal/value lookups were asked for."""
    seen = []
    for name in ("values", "goals"):
        collection = db[name]
        original = collection.find_one

        def spy(flt=None, *args, _original=original, **kwargs):
            if isinstance(flt, dict) and "_id" in flt:
                seen.append(flt["_id"])
            return _original(flt, *args, **kwargs)
        monkeypatch.setattr(collection, "find_one", spy)
    return seen


@pytest.mark.parametrize("payload", [
    {"value_id": OPERATOR},
    {"value_id": ["v1"]},
    {"value_id": 1},
    {"value_id": "$where"},
    {"value_id": "v1", "parent_goal_id": OPERATOR},
])
def test_goal_create_refuses_non_string_ids_before_querying(client, db, headers, filters, payload):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    response = client.post("/users/u1/goals", headers=headers, json={**NEW_GOAL, **payload})
    assert response.status_code == 400
    assert body(response)["code"] == "VALIDATION_ERROR"
    assert all(isinstance(i, str) for i in filters)
    assert db.goals.count_documents({}) == 1


def test_goal_create_without_value_id_is_a_validation_error(client, db, headers):
    data = body(client.post("/users/u1/goals", headers=headers, json=NEW_GOAL))
    assert data["code"] == "VALIDATION_ERROR" and data["fields"][0] == {"field": "value_id", "rule": "required", "params": {}}


@pytest.mark.parametrize("path, payload", [
    ("/users/u1/actions", {"summary": "Jog", "type": "min", "goal_id": OPERATOR}),
    ("/users/u1/actions", {"summary": "Jog", "type": "min", "goal_id": "g1", "value_id": OPERATOR}),
    ("/users/u1/actions/batch", {"actions": [{"summary": "Jog", "type": "min", "goal_id": OPERATOR}]}),
])
def test_action_create_refuses_non_string_ids(client, db, headers, filters, path, payload):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    response = client.post(path, headers=headers, json=payload)
    assert response.status_code == 400
    assert all(isinstance(i, str) for i in filters)
    assert db.actions.count_documents({}) == 0


def test_valid_ids_still_work(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    assert client.post("/users/u1/goals", headers=headers,
                       json={**NEW_GOAL, "value_id": "v1", "parent_goal_id": "g1"}).status_code == 200
