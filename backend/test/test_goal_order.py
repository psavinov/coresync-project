"""Goal order (B-115): positions among siblings, the reorder endpoint and the back-fill migration."""
import datetime
import importlib

from helpers import body, value_doc


def goal_doc(_id, value_id="v1", parent=None, user_id="u1", minutes=0, **extra):
    return {"_id": _id, "user_id": user_id, "value_id": value_id, "title": _id, "weight": 1, "parent_goal_id": parent,
            "create_date": datetime.datetime(2026, 1, 1) + datetime.timedelta(minutes=minutes), **extra}


def test_new_goals_go_last_among_their_siblings(client, db, headers):
    db.values.insert_many([value_doc(_id="v1"), value_doc(_id="v2", title="Other")])
    post = lambda payload: body(client.post("/users/u1/goals", headers=headers, json=payload))  # noqa: E731
    a = post({"title": "A", "weight": 1, "value_id": "v1"})
    b = post({"title": "B", "weight": 1, "value_id": "v1"})
    child = post({"title": "A1", "weight": 1, "value_id": "v1", "parent_goal_id": a["_id"]})
    other = post({"title": "C", "weight": 1, "value_id": "v2"})
    assert (a["position"], b["position"], child["position"], other["position"]) == (0, 1, 0, 0)


def test_reorder_one_group_of_siblings(client, db, headers):
    db.values.insert_one(value_doc(_id="v1"))
    db.goals.insert_many([goal_doc(f"g{i}", position=i, minutes=i) for i in range(3)]
                         + [goal_doc("c0", parent="g0", position=0), goal_doc("c1", parent="g0", position=1)])
    put = lambda payload: client.put("/users/u1/goals/order", headers=headers, json=payload)  # noqa: E731
    resp = put({"value_id": "v1", "parent_goal_id": None, "ids": ["g2", "g0", "g1"]})
    assert resp.status_code == 200 and [g["_id"] for g in body(resp)] == ["g2", "g0", "g1"]
    assert db.goals.find_one({"_id": "g2"})["position"] == 0
    resp = put({"value_id": "v1", "parent_goal_id": "g0", "ids": ["c1", "c0"]})
    assert [g["_id"] for g in body(resp)] == ["c1", "c0"] and db.goals.find_one({"_id": "g0"})["position"] == 1


def test_reorder_validation(client, db, headers, other_user):
    db.values.insert_one(value_doc(_id="v1"))
    db.goals.insert_many([goal_doc("g0", position=0), goal_doc("g1", position=1), goal_doc("c0", parent="g0", position=0),
                          goal_doc("x", user_id="u2", position=0)])
    put = lambda payload: client.put("/users/u1/goals/order", headers=headers, json=payload)  # noqa: E731
    assert put({"value_id": "v1", "ids": "g0"}).status_code == 400
    assert put({"value_id": "v1", "ids": ["g0", "g0"]}).status_code == 400
    assert put({"value_id": {"$ne": None}, "ids": ["g0", "g1"]}).status_code == 400
    assert body(put({"value_id": "v1", "ids": ["g0"]}))["code"] == "STALE_ORDER"            # a sibling is missing
    assert put({"value_id": "v1", "ids": ["g0", "g1", "c0"]}).status_code == 409             # not a sibling
    assert put({"value_id": "v1", "ids": ["g0", "g1", "x"]}).status_code == 409              # someone else's goal
    assert client.put("/users/u2/goals/order", headers=headers, json={"value_id": "v1", "ids": []}).status_code == 403
    assert db.goals.find_one({"_id": "g1"})["position"] == 1                                  # nothing half-applied


def test_migration_numbers_siblings_by_creation_date(db):
    db.goals.insert_many([goal_doc("b", minutes=2), goal_doc("a", minutes=1), goal_doc("c", minutes=3, position=0),
                          goal_doc("k", parent="a", minutes=5), goal_doc("o", value_id="v2", minutes=9)])
    migration = importlib.import_module("migrations.versions.0064_goal_positions")
    migration.up(db)
    order = [g["_id"] for g in db.goals.find({"value_id": "v1", "parent_goal_id": None}).sort("position", 1)]
    assert order == ["c", "a", "b"]                     # an existing position is kept; the rest follow by date
    assert db.goals.find_one({"_id": "k"})["position"] == 0 and db.goals.find_one({"_id": "o"})["position"] == 0
    migration.up(db)                                    # idempotent
    assert [g["_id"] for g in db.goals.find({"value_id": "v1", "parent_goal_id": None}).sort("position", 1)] == order
    migration.down(db)
    assert db.goals.find_one({"_id": "a"}).get("position") is None
