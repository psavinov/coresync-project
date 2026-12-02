"""First-login wizard state (I-04.17)."""
from conftest import auth


def test_progress_is_stored_and_returned_with_the_user(client, db, user, headers):
    resp = client.put("/users/u1/onboarding", headers=headers,
                      json={"status": "in_progress", "step": 2, "value_ids": ["v1", "v2", "v3"]})
    assert resp.status_code == 200
    state = resp.get_json()["onboarding"]
    assert state["status"] == "in_progress" and state["step"] == 2 and state["value_ids"] == ["v1", "v2", "v3"]
    assert state["goal_ids"] == [] and "finished_at" not in state
    stored = db.users.find_one({"_id": "u1"})["onboarding"]
    assert stored["step"] == 2
    patched = client.patch("/users/u1", headers=headers, json={"name": "New Name"}).get_json()
    assert patched["onboarding"]["step"] == 2


def test_done_and_skipped_are_final_states_with_a_time(client, db, user, headers):
    for status in ("done", "skipped"):
        state = client.put("/users/u1/onboarding", headers=headers, json={"status": status, "step": 5}).get_json()["onboarding"]
        assert state["status"] == status and state["finished_at"]


def test_a_new_user_has_no_onboarding_yet(client, db, user, headers):
    assert client.patch("/users/u1", headers=headers, json={"name": "X"}).get_json()["onboarding"] is None


def test_bad_bodies_are_rejected(client, db, user, headers):
    for payload in ({"status": "maybe"}, {"status": "done", "step": 9}, {"status": "done", "step": "2"},
                    {"status": "done", "step": True}, {"status": "in_progress", "value_ids": "v1"},
                    {"status": "in_progress", "goal_ids": ["x"] * 11}, {"status": "in_progress", "value_ids": [1]}):
        assert client.put("/users/u1/onboarding", headers=headers, json=payload).status_code == 400, payload
    assert "onboarding" not in db.users.find_one({"_id": "u1"})


def test_only_the_owner(client, db, user, other_user):
    assert client.put("/users/u2/onboarding", headers=auth("u1"), json={"status": "done"}).status_code == 403
    assert client.put("/users/u1/onboarding", json={"status": "done"}).status_code == 401
