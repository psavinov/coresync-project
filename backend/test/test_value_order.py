"""Value order (I-04.10): positions, the reorder endpoint and the back-fill migration."""
import importlib

from helpers import body, value_doc, items


def ids(resp):
    return [v["_id"] for v in items(resp)]


def test_new_values_go_last_and_the_list_follows_positions(client, db, headers):
    for title, weight in (("Family", 2), ("Health", 5), ("Fun", 1)):
        assert client.post("/users/u1/values", headers=headers,
                           json={"title": title, "weight": weight, "color": "#ff0000", "custom": True}).status_code == 200
    listed = items(client.get("/users/u1/values", headers=headers))
    assert [(v["title"], v["position"]) for v in listed] == [("Family", 0), ("Health", 1), ("Fun", 2)]


def test_reorder_sets_positions_identically_for_every_client(client, db, headers):
    db.values.insert_many([value_doc(_id=f"v{i}", title=f"V{i}", position=i) for i in range(3)])
    resp = client.put("/users/u1/values/order", headers=headers, json={"ids": ["v2", "v0", "v1"]})
    assert resp.status_code == 200 and ids(resp) == ["v2", "v0", "v1"]
    assert ids(client.get("/users/u1/values", headers=headers)) == ["v2", "v0", "v1"]
    assert db.values.find_one({"_id": "v2"})["position"] == 0


def test_reorder_validation(client, db, headers, other_user):
    db.values.insert_many([value_doc(_id="v0", position=0), value_doc(_id="v1", title="Other", position=1),
                           value_doc(_id="x", user_id="u2", title="Theirs", position=0)])
    put = lambda payload: client.put("/users/u1/values/order", headers=headers, json=payload)  # noqa: E731
    assert put({"ids": "v0"}).status_code == 400
    assert put({"ids": ["v0", "v0"]}).status_code == 400
    assert body(put({"ids": ["v0"]}))["code"] == "STALE_ORDER"                 # a value is missing
    assert put({"ids": ["v0", "v1", "x"]}).status_code == 409                   # someone else's value
    assert client.put("/users/u2/values/order", headers=headers, json={"ids": []}).status_code == 403
    assert db.values.find_one({"_id": "v1"})["position"] == 1                  # nothing half-applied


def test_migration_backfills_by_importance_then_title(db):
    db.values.insert_many([value_doc(_id="a", title="B", weight=3), value_doc(_id="b", title="A", weight=3),
                           value_doc(_id="c", title="C", weight=5), value_doc(_id="d", user_id="u2", title="D")])
    migration = importlib.import_module("migrations.versions.0026_value_positions")
    migration.up(db)
    order = [v["_id"] for v in db.values.find({"user_id": "u1"}).sort("position", 1)]
    assert order == ["c", "b", "a"] and db.values.find_one({"_id": "d"})["position"] == 0
    migration.down(db)
    assert db.values.find_one({"_id": "a"}).get("position") is None
