"""Forgotten-password reset (plans/11 I-05.06)."""
import re

import pytest

from conftest import auth
from helpers import body
from util.passwords import verify_password


def link_token(mail):
    return re.search(r"reset-password\?token=([\w-]+)", mail.get_body(("plain",)).get_content()).group(1)


def test_forgot_sends_link_for_known_email(client, db, user, outbox):
    resp = client.post("/auth/forgot", json={"email": "  USER@example.com "})
    assert resp.status_code == 200 and body(resp)["sent"] is True
    assert len(outbox) == 1 and outbox[0]["Subject"] == "Reset your CoreSync password"


def test_forgot_same_answer_for_unknown_email(client, db, outbox):
    known_shape = body(client.post("/auth/forgot", json={"email": "nobody@example.com"}))
    assert known_shape["sent"] is True and outbox == []
    assert client.post("/auth/forgot", json={}).status_code == 200


def test_reset_changes_password_revokes_sessions_and_notifies(client, db, user, outbox):
    client.post("/auth/forgot", json={"email": "user@example.com"})
    token = link_token(outbox[0])
    db.sessions.insert_one({"_id": "s1", "user_id": "u1"})
    resp = client.post("/auth/reset", json={"token": token, "password": "brand-New-passphrase-7"})
    assert resp.status_code == 200 and body(resp) == {"reset": True}
    stored = db.users.find_one({"_id": "u1"})
    assert verify_password("brand-New-passphrase-7", stored["password"])
    assert stored["token_version"] == 1 and stored["email_verified"] is True
    assert db.sessions.count_documents({"user_id": "u1"}) == 0
    assert outbox[-1]["Subject"] == "Your CoreSync password was changed"
    # old access tokens stop working (token_version bumped)
    assert client.get("/users/u1/values", headers=auth("u1")).status_code == 401
    # the link works once
    assert client.post("/auth/reset", json={"token": token, "password": "another-Passphrase-8"}).status_code == 400


def test_weak_password_keeps_the_link_valid(client, db, user, outbox):
    client.post("/auth/forgot", json={"email": "user@example.com"})
    token = link_token(outbox[0])
    resp = client.post("/auth/reset", json={"token": token, "password": "password123"})
    assert resp.status_code == 400 and "breaches" in body(resp)["message"]
    assert client.post("/auth/reset", json={"token": token, "password": "brand-New-passphrase-7"}).status_code == 200


@pytest.mark.parametrize("payload", [{"token": "x" * 43, "password": "brand-New-passphrase-7"},
                                     {"password": "brand-New-passphrase-7"}, {"token": "x" * 43}])
def test_reset_rejects_bad_requests(client, db, payload):
    assert client.post("/auth/reset", json=payload).status_code == 400


def test_new_forgot_request_invalidates_previous_link(client, db, user, outbox):
    client.post("/auth/forgot", json={"email": "user@example.com"})
    client.post("/auth/forgot", json={"email": "user@example.com"})
    first, second = link_token(outbox[0]), link_token(outbox[1])
    assert client.post("/auth/reset", json={"token": first, "password": "brand-New-passphrase-7"}).status_code == 400
    assert client.post("/auth/reset", json={"token": second, "password": "brand-New-passphrase-7"}).status_code == 200


def test_check_reset_link_is_read_only_and_says_when_a_link_is_used_or_broken(client, db, user, outbox):
    """B-063: the dialog asks before showing the form."""
    client.post("/auth/forgot", json={"email": "user@example.com"})
    token = link_token(outbox[0])
    for _ in range(2):                                                       # checking doesn't consume it
        resp = client.post("/auth/reset/check", json={"token": token})
        assert resp.status_code == 200 and body(resp) == {"valid": True}
    assert client.post("/auth/reset", json={"token": token, "password": "brand-New-passphrase-7"}).status_code == 200
    for payload in ({"token": token}, {"token": "x" * 40}, {"token": 12}, {}):
        resp = client.post("/auth/reset/check", json=payload)
        assert resp.status_code == 400 and body(resp)["code"] == "INVALID_LINK"
