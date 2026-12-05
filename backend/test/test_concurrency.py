"""ETags and If-Match for updates (I-15.06)."""
import pytest
from helpers import action_doc, body, goal_doc, value_doc

NEW_VALUE = {"title": "Health", "weight": 4, "color": "#00ff00", "custom": True}


@pytest.fixture
def value(client, headers):
    return body(client.post("/users/u1/values", headers=headers, json=dict(NEW_VALUE)))


def patch(client, headers, value_id, payload, if_match=None):
    extra = {"If-Match": if_match} if if_match is not None else {}
    return client.patch(f"/users/u1/values/{value_id}", headers={**headers, **extra}, json=payload)


def test_new_items_start_at_version_0_and_each_patch_bumps_it(client, db, headers, value):
    assert value["version"] == 0
    resp = patch(client, headers, value["_id"], {"title": "Health 2"})
    assert resp.status_code == 200 and resp.headers["ETag"] == '"1"'
    assert body(resp)["version"] == 1
    assert db.values.find_one({"_id": value["_id"]})["version"] == 1


def test_concurrent_edit_from_two_devices_returns_412(client, db, headers, value):
    loaded = f'"{value["version"]}"'                     # both devices loaded version 0
    phone = patch(client, headers, value["_id"], {"title": "From the phone"}, if_match=loaded)
    assert phone.status_code == 200 and phone.headers["ETag"] == '"1"'
    laptop = patch(client, headers, value["_id"], {"title": "From the laptop"}, if_match=loaded)
    assert laptop.status_code == 412
    assert body(laptop)["code"] == "PRECONDITION_FAILED"
    assert laptop.headers["ETag"] == '"1"'                # what to reload
    stored = db.values.find_one({"_id": value["_id"]})
    assert stored["title"] == "From the phone" and stored["version"] == 1
    assert db.entity_changes.count_documents({"entity_id": value["_id"], "after": "From the laptop"}) == 0
    # After reloading, the laptop's edit goes through.
    retry = patch(client, headers, value["_id"], {"title": "From the laptop"}, if_match=laptop.headers["ETag"])
    assert retry.status_code == 200 and retry.headers["ETag"] == '"2"'


def test_without_if_match_last_write_wins_as_before(client, db, headers, value):
    assert patch(client, headers, value["_id"], {"title": "A"}).status_code == 200
    assert patch(client, headers, value["_id"], {"title": "B"}).status_code == 200
    assert db.values.find_one({"_id": value["_id"]})["title"] == "B"


@pytest.mark.parametrize("header, status", [("*", 200), ('W/"0"', 200), ('"5", "0"', 200), ('"7"', 412),
                                            ("garbage", 412), ('""', 412)])
def test_if_match_forms(client, headers, value, header, status):
    assert patch(client, headers, value["_id"], {"title": "X"}, if_match=header).status_code == status


def test_documents_written_before_versions_count_as_version_0(client, db, headers, value):
    db.values.update_one({"_id": value["_id"]}, {"$unset": {"version": ""}})
    resp = patch(client, headers, value["_id"], {"title": "Old doc"}, if_match='"0"')
    assert resp.status_code == 200 and resp.headers["ETag"] == '"1"'


def test_missing_item_is_still_404(client, headers):
    resp = patch(client, headers, "nope", {"title": "X"}, if_match='"0"')
    assert resp.status_code == 404 and body(resp)["code"] == "NOT_FOUND"


def test_clients_cannot_set_the_version(client, db, headers):
    created = body(client.post("/users/u1/values", headers=headers, json={**NEW_VALUE, "version": 40}))
    assert created["version"] == 0
    patched = patch(client, headers, created["_id"], {"version": 99, "title": "Y"})
    assert body(patched)["version"] == 1


def test_goals_and_actions_too(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())                     # stored before I-15.06: no version field = 0
    db.actions.insert_one(action_doc())
    for path, payload in (("/users/u1/goals/g1", {"title": "Run 5k"}), ("/users/u1/actions/a1", {"summary": "Jog"})):
        ok = client.patch(path, headers={**headers, "If-Match": '"0"'}, json=payload)
        assert ok.status_code == 200 and ok.headers["ETag"] == '"1"', path
        stale = client.patch(path, headers={**headers, "If-Match": '"0"'}, json=payload)
        assert stale.status_code == 412 and body(stale)["code"] == "PRECONDITION_FAILED", path
    assert db.goals.find_one({"_id": "g1"})["version"] == 1 and db.actions.find_one({"_id": "a1"})["version"] == 1


def test_cors_and_spec(app):
    with app.test_client() as c:
        pre = c.options("/api/v1/users/u1/values/v1", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "If-Match"})
        assert "if-match" in pre.headers.get("Access-Control-Allow-Headers", "").lower()
    from api_docs import build_spec
    from app_factory import create_app
    op = build_spec(create_app({"TESTING": True}))["paths"]["/api/v1/users/{user_id}/values/{value_id}"]["patch"]
    assert "If-Match" in [p["name"] for p in op["parameters"]]
    assert op["x-error-codes"]["412"] == ["PRECONDITION_FAILED"]


def test_the_achieved_cascade_bumps_children_versions(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", parent_goal_id="g1")])
    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True, "update_children": True})
    stale = client.patch("/users/u1/goals/g2", headers={**headers, "If-Match": '"0"'}, json={"title": "Old view"})
    assert stale.status_code == 412
