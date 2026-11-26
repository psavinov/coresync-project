"""Email verification (plans/11 I-05.05)."""
import re
from unittest import mock

import pytest

from controller import user_controller
from helpers import body

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "Ada", "email": "ada@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "p", "language": "es"}


def token_from(mail):
    text = mail.get_body(("plain",)).get_content()
    return re.search(r"verify-email\?token=([\w-]+)", text).group(1)


@pytest.fixture
def human():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


def test_signup_sends_verification_in_users_language(client, db, human, outbox):
    data = body(client.post("/users", json=SIGNUP))
    assert data["email_verified"] is False
    assert len(outbox) == 1
    mail = outbox[0]
    assert mail["To"] == "ada@example.com"
    assert mail["Subject"] == "Confirma tu correo electrónico para CoreSync"
    assert "http://localhost:3000/verify-email?token=" in mail.get_body(("plain",)).get_content()


def test_verify_link_marks_verified_once(client, db, human, outbox):
    user_id = body(client.post("/users", json=SIGNUP))["_id"]
    token = token_from(outbox[0])
    resp = client.post("/auth/verify-email", json={"token": token})
    assert resp.status_code == 200 and body(resp) == {"email_verified": True}
    assert db.users.find_one({"_id": user_id})["email_verified"] is True
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400   # single use


@pytest.mark.parametrize("payload", [{}, {"token": "x" * 43}, {"token": 5}])
def test_invalid_tokens(client, db, payload):
    resp = client.post("/auth/verify-email", json=payload)
    assert resp.status_code == 400 and "invalid or has expired" in body(resp)["message"]


def test_email_change_sends_link_to_new_address(client, db, human, outbox, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True}})
    resp = client.patch("/users/u1", headers=headers, json={"email": "new@example.com"})
    assert body(resp)["email_verified"] is False
    assert outbox[-1]["To"] == "new@example.com"
    token = token_from(outbox[-1])
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 200
    assert db.users.find_one({"_id": "u1"})["email_verified"] is True


def test_link_for_previous_address_does_not_verify_new_one(client, db, human, outbox):
    user_id = body(client.post("/users", json=SIGNUP))["_id"]
    token = token_from(outbox[0])
    db.users.update_one({"_id": user_id}, {"$set": {"email": "other@example.com"}})
    assert client.post("/auth/verify-email", json={"token": token}).status_code == 400
    assert db.users.find_one({"_id": user_id})["email_verified"] is False


def test_same_email_patch_sends_nothing(client, db, outbox, headers, user):
    client.patch("/users/u1", headers=headers, json={"email": "user@example.com"})
    assert outbox == []


def test_resend(client, db, outbox, headers, user):
    resp = client.post("/auth/verify-email/resend", headers=headers)
    assert body(resp) == {"email_verified": False, "sent": True}
    assert len(outbox) == 1 and outbox[0]["To"] == "user@example.com"
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True}})
    assert body(client.post("/auth/verify-email/resend", headers=headers)) == {"email_verified": True, "sent": False}
    assert len(outbox) == 1


def test_resend_requires_auth(client):
    assert client.post("/auth/verify-email/resend").status_code == 401


def test_email_failure_never_breaks_signup(client, db, human, caplog):
    from email_delivery import outbox as outbox_module
    with mock.patch.object(outbox_module, "_send_now", side_effect=OSError("smtp down")):
        assert client.post("/users", json=SIGNUP).status_code == 200
    assert "Could not send verify_email email" in caplog.text


def test_with_redis_broker_the_email_is_queued(client, db, human, monkeypatch):
    from email_delivery import outbox as outbox_module
    sent = []
    monkeypatch.setattr(outbox_module, "runtime", mock.Mock(broker=object()))
    monkeypatch.setattr(outbox_module, "enqueue", lambda actor, *args: sent.append((actor.actor_name, args[0])))
    client.post("/users", json=SIGNUP)
    assert sent == [("send_templated_email", "verify_email")]
