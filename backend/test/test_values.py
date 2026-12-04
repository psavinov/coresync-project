from helpers import body, goal_doc, value_doc, items

NEW_VALUE = {"title": "Health", "weight": 4, "color": "#00ff00", "custom": True}
FULL_UPDATE = {"title": "Family", "custom": False, "weight": 5, "color": "#123456"}


def test_create_value(client, db, headers):
    resp = client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE))
    assert resp.status_code == 200
    data = body(resp)
    stored = db.values.find_one({"_id": data["_id"]})
    assert stored["user_id"] == "u1" and stored["title"] == "Health"


def test_create_value_forces_path_user_id(client, db, headers):
    data = body(client.post("/users/u1/values", headers=headers, json={**NEW_VALUE, "user_id": "u2"}))
    assert db.values.find_one({"_id": data["_id"]})["user_id"] == "u1"


def test_create_values_get_distinct_ids(client, db, headers):
    a = body(client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE)))
    b = body(client.post("/users/u1/values", headers=headers, json={**NEW_VALUE, "title": "X"}))
    assert a["_id"] != b["_id"]


def test_create_value_requires_auth(client, user):
    assert client.post("/users/u1/values", json=NEW_VALUE).status_code == 401


def test_create_value_rejects_duplicate_title(client, db, headers):
    client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE))
    assert client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE)).status_code == 400


def test_create_value_invalid_body_returns_400(client, headers):
    assert client.post("/users/u1/values", headers=headers, json={"title": "x"}).status_code == 400


def test_get_values_only_returns_own(client, db, headers, other_user):
    db.values.insert_many([value_doc(), value_doc(_id="v2", title="Wealth"), value_doc("u2", "v3")])
    resp = client.get("/users/u1/values", headers=headers)
    assert resp.status_code == 200
    assert sorted(v["_id"] for v in items(resp)) == ["v1", "v2"]
    assert items(resp)[0]["create_date"] == "2024-01-01T00:00:00"


def test_get_values_empty(client, headers):
    resp = client.get("/users/u1/values", headers=headers)
    assert resp.status_code == 200 and items(resp) == []


def test_get_values_forbidden_for_other_user(client, headers, other_user):
    assert client.get("/users/u2/values", headers=headers).status_code == 403


def test_update_value_full_payload(client, db, headers):
    db.values.insert_one(value_doc())
    resp = client.patch("/users/u1/values/v1", headers=headers, json=FULL_UPDATE)
    assert resp.status_code == 200
    assert body(resp)["weight"] == 5
    stored = db.values.find_one({"_id": "v1"})
    assert stored["color"] == "#123456"
    assert stored["last_modified_date"] > value_doc()["last_modified_date"]


def test_update_value_partial(client, db, headers):
    db.values.insert_one(value_doc())
    assert client.patch("/users/u1/values/v1", headers=headers, json={"weight": 2}).status_code == 200


def test_update_missing_value_404(client, headers):
    assert client.patch("/users/u1/values/nope", headers=headers, json=FULL_UPDATE).status_code == 404


def test_update_value_cannot_touch_foreign_value(client, db, headers, other_user):
    db.values.insert_one(value_doc("u2", "v9"))
    try:
        client.patch("/users/u1/values/v9", headers=headers, json=FULL_UPDATE)
    except Exception:
        pass
    assert db.values.find_one({"_id": "v9"})["weight"] == 3


def test_delete_value(client, db, headers):
    db.values.insert_one(value_doc())
    resp = client.delete("/users/u1/values/v1", headers=headers)
    assert resp.status_code == 200
    assert body(resp)["_id"] == "v1"
    assert db.values.count_documents({}) == 0


def test_delete_value_with_goals_rejected(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    resp = client.delete("/users/u1/values/v1", headers=headers)
    assert resp.status_code == 400
    assert db.values.count_documents({}) == 1


def test_delete_missing_value_404(client, headers):
    assert client.delete("/users/u1/values/nope", headers=headers).status_code == 404


def test_delete_value_ignores_other_users_goals(client, db, headers, other_user):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc("u2", "g9", value_id="v1"))
    assert client.delete("/users/u1/values/v1", headers=headers).status_code == 200
