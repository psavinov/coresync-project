"""Change password and active sessions (plans/11 I-05.07, I-05.08)."""
import datetime

import pytest

from conftest import auth, insert_user
from helpers import body
from util.passwords import verify_password

NEW = "brand-New-passphrase-7"


@pytest.fixture
def two_sessions(db, user):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)   # expiry is checked against now
    db.sessions.insert_many([
        {"_id": "s-here", "user_id": "u1", "created_at": now, "last_used_at": now,
         "expires_at": now + datetime.timedelta(days=7), "user_agent": "Firefox on macOS"},
        {"_id": "s-phone", "user_id": "u1", "created_at": now - datetime.timedelta(days=1),
         "last_used_at": now - datetime.timedelta(hours=3),
         "expires_at": now + datetime.timedelta(days=6), "user_agent": "Safari on iPhone"},
        {"_id": "s-other-user", "user_id": "u2", "created_at": now, "last_used_at": now,
         "expires_at": now + datetime.timedelta(days=7)},
    ])
    return auth("u1", sid="s-here")


def change(client, headers, current="secret123", new=NEW):
    return client.post("/users/u1/password", headers=headers, json={"current_password": current, "new_password": new})


def test_change_password_keeps_this_session_only(client, db, two_sessions, outbox):
    resp = change(client, two_sessions)
    assert resp.status_code == 200
    new_token = body(resp)["token"]
    stored = db.users.find_one({"_id": "u1"})
    assert verify_password(NEW, stored["password"]) and stored["token_version"] == 1
    assert {s["_id"] for s in db.sessions.find({"user_id": "u1"})} == {"s-here"}
    assert db.sessions.count_documents({"user_id": "u2"}) == 1
    assert client.get("/users/u1/values", headers=two_sessions).status_code == 401      # old token dead
    assert client.get("/users/u1/values", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200
    assert outbox[-1]["Subject"] == "Your CoreSync password was changed"


@pytest.mark.parametrize("current, new, message", [
    ("wrong-one", NEW, "current password is incorrect"),
    ("secret123", "", "required"),
    ("secret123", "secret123", "different"),
    ("secret123", "password123", "breaches"),
])
def test_change_password_validation(client, db, two_sessions, current, new, message):
    resp = change(client, two_sessions, current, new)
    assert resp.status_code == 400 and message in body(resp)["message"]
    assert db.users.find_one({"_id": "u1"}).get("token_version", 0) == 0


def test_google_only_account(client, db):
    insert_user(db, user_id="g1", email="g@example.com", source="google")
    db.users.update_one({"_id": "g1"}, {"$unset": {"password": ""}})
    resp = client.post("/users/g1/password", headers=auth("g1"), json={"current_password": "x", "new_password": NEW})
    assert resp.status_code == 400 and "Google" in body(resp)["message"]


def test_other_users_password_is_forbidden(client, db, two_sessions, other_user):
    assert client.post("/users/u2/password", headers=two_sessions,
                       json={"current_password": "secret123", "new_password": NEW}).status_code == 403


def test_list_sessions_marks_current_and_sorts(client, db, two_sessions):
    data = body(client.get("/users/u1/sessions", headers=two_sessions))
    assert [s["id"] for s in data] == ["s-here", "s-phone"]
    assert data[0]["current"] is True and data[1]["current"] is False
    assert data[1]["user_agent"] == "Safari on iPhone"
    assert "current_hash" not in str(data)


def test_revoke_other_session(client, db, two_sessions):
    resp = client.delete("/users/u1/sessions/s-phone", headers=two_sessions)
    assert body(resp) == {"revoked": "s-phone", "current": False}
    assert db.sessions.find_one({"_id": "s-phone"}) is None
    assert client.get("/users/u1/values", headers=auth("u1", sid="s-phone")).status_code == 401


def test_revoke_current_session_and_unknown(client, db, two_sessions):
    assert body(client.delete("/users/u1/sessions/s-here", headers=two_sessions))["current"] is True
    assert client.delete("/users/u1/sessions/s-other-user", headers=auth("u1")).status_code == 404
