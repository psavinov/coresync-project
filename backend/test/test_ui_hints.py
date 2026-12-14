"""Contextual tips (DS-20): per-account dismissals, global off switch, reset."""
import re
from pathlib import Path

from conftest import auth
from util.ui_hints import HINT_IDS, MAX_DISMISSED


def put(client, headers, body, user_id="u1"):
    return client.put(f"/api/v1/users/{user_id}/ui-hints", headers=headers, json=body)


def test_defaults_on_an_older_document(client, user, headers):
    assert client.patch("/users/u1", headers=headers, json={"name": "X"}).get_json()["ui_hints"] == {
        "off": False, "dismissed": []}


def test_dismiss_is_stored_once_and_returned_with_the_user(client, db, user, headers):
    for _ in range(2):
        resp = put(client, headers, {"dismiss": "values.reorder"})
        assert resp.status_code == 200 and resp.get_json()["ui_hints"] == {"off": False, "dismissed": ["values.reorder"]}
    assert db.users.find_one({"_id": "u1"})["ui_hints"]["dismissed"] == ["values.reorder"]
    # another device: the user JSON from any login / refresh / profile call carries it
    assert client.patch("/users/u1", headers=headers, json={"name": "Y"}).get_json()["ui_hints"]["dismissed"] == [
        "values.reorder"]


def test_off_and_reset(client, db, user, headers):
    put(client, headers, {"dismiss": "map.overview"})
    assert put(client, headers, {"off": True}).get_json()["ui_hints"] == {"off": True, "dismissed": ["map.overview"]}
    assert put(client, headers, {"reset": True}).get_json()["ui_hints"] == {"off": False, "dismissed": []}


def test_bad_bodies_are_rejected(client, db, user, headers):
    for body in ({}, {"dismiss": "nope"}, {"dismiss": 1}, {"off": "yes"}, {"reset": False},
                 {"dismiss": "goal.targets", "off": True}):
        assert put(client, headers, body).status_code == 400, body
    assert "ui_hints" not in db.users.find_one({"_id": "u1"})


def test_the_list_is_capped(client, db, user, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"ui_hints.dismissed": [f"old{i}" for i in range(MAX_DISMISSED)]}})
    put(client, headers, {"dismiss": "goal.targets"})
    assert len(db.users.find_one({"_id": "u1"})["ui_hints"]["dismissed"]) == MAX_DISMISSED


def test_only_the_owner(client, user, other_user):
    assert put(client, auth("u1"), {"off": True}, user_id="u2").status_code == 403
    assert client.put("/api/v1/users/u1/ui-hints", json={"off": True}).status_code == 401


def test_exported_and_erased_with_the_account(client, db, user, headers):
    import io
    import json
    import zipfile
    db.users.update_one({"_id": "u1"}, {"$set": {"ui_hints": {"off": True, "dismissed": ["today.swipe"]}}})
    archive = zipfile.ZipFile(io.BytesIO(client.get("/users/u1/export", headers=headers).data))
    assert json.loads(archive.read("account.json"))["ui_hints"]["dismissed"] == ["today.swipe"]
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert db.users.find_one({"_id": "u1"}) is None


def test_the_spa_registry_lists_the_same_ids():
    registry = (Path(__file__).parents[2] / "frontend/coresync/src/hints/registry.js").read_text()
    assert tuple(re.findall(r"^\s+id: '([a-z.]+)'", registry, re.M)) == HINT_IDS


def test_analytics_events_use_the_same_ids():
    import json
    events = json.loads((Path(__file__).parents[1] / "src/analytics/events.json").read_text())["events"]
    for name in ("hint_shown", "hint_dismissed", "hint_done"):
        assert tuple(events[name]["props"]["hint"]) == HINT_IDS
    assert events["hints_turned_off"]["props"] == {}
