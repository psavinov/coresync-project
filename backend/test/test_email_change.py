"""Email change with confirmation and a notice to the current address (B-018, threat model A13)."""
import re

import pytest

from conftest import auth, insert_user
from helpers import body


def mails_to(outbox, address):
    return [m for m in outbox if m["To"] == address]


def text_of(mail):
    return mail.get_body(("plain",)).get_content()


def link_token(outbox, address, path):
    """Token from the last `/<path>?token=` link emailed to `address`."""
    for mail in reversed(mails_to(outbox, address)):
        found = re.search(rf"/{path}\?token=([\w-]+)", text_of(mail))
        if found:
            return found.group(1)
    raise AssertionError(f"no /{path} link sent to {address}")


@pytest.fixture
def verified(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True, "name": "Ada"}})
    return "u1"


def request_change(client, headers, email="new@example.com"):
    return client.patch("/users/u1", headers=headers, json={"email": email})


def test_request_keeps_the_address_and_notifies_both(client, db, verified, headers, outbox):
    resp = request_change(client, headers)
    assert resp.status_code == 200
    data = body(resp)
    assert data["email"] == "user@example.com" and data["email_verified"] is True
    assert data["pending_email"] == "new@example.com"

    confirm = mails_to(outbox, "new@example.com")
    assert len(confirm) == 1 and confirm[0]["Subject"] == "Confirm your new email address"
    notice = mails_to(outbox, "user@example.com")
    assert len(notice) == 1 and notice[0]["Subject"] == "Your CoreSync email is being changed"
    assert "new@example.com" in text_of(notice[0]) and "/cancel-email-change?token=" in text_of(notice[0])
    assert "/forgot-password" in text_of(notice[0])

    # The current address still logs in and still gets password resets.
    assert db.users.find_one({"_id": "u1"})["email"] == "user@example.com"
    client.post("/auth/forgot", json={"email": "user@example.com"})
    assert "/reset-password?token=" in text_of(mails_to(outbox, "user@example.com")[-1])
    client.post("/auth/forgot", json={"email": "new@example.com"})
    assert not any("/reset-password" in text_of(m) for m in mails_to(outbox, "new@example.com"))


def test_confirm_switches_and_tells_the_old_address(client, db, verified, headers, outbox):
    request_change(client, headers)
    token = link_token(outbox, "new@example.com", "confirm-email")
    resp = client.post("/auth/email-change/confirm", json={"token": token})
    assert resp.status_code == 200 and body(resp) == {"email": "new@example.com", "email_verified": True}

    stored = db.users.find_one({"_id": "u1"})
    assert stored["email"] == "new@example.com" and stored["email_verified"] is True
    assert "pending_email" not in stored and "pending_email_requested_at" not in stored
    done = mails_to(outbox, "user@example.com")[-1]
    assert done["Subject"] == "Your CoreSync email was changed"
    assert "new@example.com" in text_of(done) and "security@coresync.me" in text_of(done)
    assert db.notifications.find_one({"user_id": "u1", "i18n.code": "EMAIL_CHANGED"}) is not None
    # Single use; the cancel link is void now.
    assert client.post("/auth/email-change/confirm", json={"token": token}).status_code == 400
    cancel = link_token(outbox, "user@example.com", "cancel-email-change")
    assert client.post("/auth/email-change/cancel", json={"token": cancel}).status_code == 400


def test_cancel_link_from_the_notice(client, db, verified, headers, outbox):
    request_change(client, headers)
    cancel = link_token(outbox, "user@example.com", "cancel-email-change")
    assert body(client.post("/auth/email-change/cancel", json={"token": cancel})) == {"cancelled": True}
    assert "pending_email" not in db.users.find_one({"_id": "u1"})
    confirm = link_token(outbox, "new@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": confirm}).status_code == 400
    assert db.users.find_one({"_id": "u1"})["email"] == "user@example.com"


def test_cancel_from_settings(client, db, verified, headers, outbox):
    request_change(client, headers)
    assert body(client.delete("/users/u1/pending-email", headers=headers)) == {"cancelled": True}
    assert body(client.delete("/users/u1/pending-email", headers=headers)) == {"cancelled": False}
    confirm = link_token(outbox, "new@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": confirm}).status_code == 400
    insert_user(db, user_id="u2", email="other@example.com")
    assert client.delete("/users/u2/pending-email", headers=headers).status_code == 403


def test_password_change_cancels_a_pending_change(client, db, verified, headers, outbox):
    """The owner securing the account (reset via the current address) stops the attacker's change."""
    request_change(client, headers, "attacker@example.com")
    client.post("/auth/forgot", json={"email": "user@example.com"})
    reset = link_token(outbox, "user@example.com", "reset-password")
    resp = client.post("/auth/reset", json={"token": reset, "password": "A-much-better-passphrase-42"})
    assert resp.status_code == 200, body(resp)
    assert "pending_email" not in db.users.find_one({"_id": "u1"})
    confirm = link_token(outbox, "attacker@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": confirm}).status_code == 400


def test_a_new_request_replaces_the_previous_one(client, db, verified, headers, outbox):
    request_change(client, headers, "first@example.com")
    first = link_token(outbox, "first@example.com", "confirm-email")
    request_change(client, headers, "second@example.com")
    assert db.users.find_one({"_id": "u1"})["pending_email"] == "second@example.com"
    assert client.post("/auth/email-change/confirm", json={"token": first}).status_code == 400
    second = link_token(outbox, "second@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": second}).status_code == 200


def test_address_taken_meanwhile(client, db, verified, headers, outbox):
    request_change(client, headers)
    insert_user(db, user_id="u2", email="new@example.com")
    token = link_token(outbox, "new@example.com", "confirm-email")
    resp = client.post("/auth/email-change/confirm", json={"token": token})
    assert resp.status_code == 400 and body(resp)["code"] == "EMAIL_TAKEN"
    assert db.users.find_one({"_id": "u1"})["email"] == "user@example.com"


def test_request_validation(client, db, verified, headers, outbox):
    insert_user(db, user_id="u2", email="other@example.com")
    assert body(request_change(client, headers, "other@example.com"))["code"] == "EMAIL_TAKEN"
    assert request_change(client, headers, "x@guerrillamail.com").status_code == 400
    # Saving the profile with the current address (any case) starts nothing.
    resp = body(client.patch("/users/u1", headers=headers, json={"email": "USER@example.com", "name": "Ada L"}))
    assert resp["pending_email"] is None and resp["name"] == "Ada L"
    assert outbox == []


@pytest.mark.parametrize("payload", [{}, {"token": "x" * 43}, {"token": 5}])
def test_invalid_links(client, db, payload):
    assert client.post("/auth/email-change/confirm", json=payload).status_code == 400
    assert client.post("/auth/email-change/cancel", json=payload).status_code == 400


def test_signed_in_session_survives_and_sees_the_new_address(client, db, verified, headers, outbox):
    request_change(client, headers)
    client.post("/auth/email-change/confirm", json={"token": link_token(outbox, "new@example.com", "confirm-email")})
    resp = client.patch("/users/u1", headers=auth("u1"), json={"name": "Ada"})
    assert body(resp)["email"] == "new@example.com" and body(resp)["pending_email"] is None


# ------------------------------------------------- SF-008 / SF-014: enumeration oracle and mail caps

@pytest.fixture
def limits_on(app, monkeypatch):
    monkeypatch.setitem(app.config, "RATELIMIT_ENABLED", True)


def test_stale_login_learns_nothing_about_taken_addresses(client, db, verified, outbox):
    """SF-008: re-auth comes before the lookup, so taken and free addresses answer the same."""
    insert_user(db, user_id="u2", email="other@example.com")
    stale = auth("u1", auth_time=int(__import__("time").time()) - 3600)
    taken = client.patch("/users/u1", headers=stale, json={"email": "other@example.com"})
    free = client.patch("/users/u1", headers=stale, json={"email": "nobody-here@example.org"})
    assert taken.status_code == free.status_code == 401
    assert body(taken)["code"] == body(free)["code"] == "REAUTH_REQUIRED"
    assert outbox == []


def test_email_change_requests_are_capped_per_account(client, db, verified, headers, outbox, limits_on):
    """SF-008/SF-014: every attempt counts, taken addresses included; past the cap no lookup and no mail."""
    insert_user(db, user_id="u2", email="other@example.com")
    assert body(request_change(client, headers, "other@example.com"))["code"] == "EMAIL_TAKEN"
    assert request_change(client, headers, "a@example.com").status_code == 200
    assert request_change(client, headers, "b@example.com").status_code == 200
    sent = len(outbox)
    over = request_change(client, headers, "c@example.com")
    assert over.status_code == 429 and body(over)["code"] == "RATE_LIMITED"
    assert request_change(client, headers, "other@example.com").status_code == 429   # no oracle past the cap
    assert len(outbox) == sent and db.users.find_one({"_id": "u1"})["pending_email"] == "b@example.com"
    # Saving the profile with the current address isn't an email change and isn't limited.
    assert client.patch("/users/u1", headers=headers, json={"name": "Ada L"}).status_code == 200


def test_reset_mails_capped_per_account_whatever_the_ip(client, db, verified, outbox, limits_on):
    """SF-014: the per-IP limit alone let many IPs flood one account; the answer never changes."""
    answers = [client.post("/auth/forgot", json={"email": "user@example.com"},
                           environ_base={"REMOTE_ADDR": f"203.0.113.{i}"}) for i in range(6)]
    assert {a.status_code for a in answers} == {200} and len({a.data for a in answers}) == 1
    assert len(mails_to(outbox, "user@example.com")) == 3


def test_confirmation_to_the_new_address_carries_no_account_name(client, db, verified, headers, outbox):
    """SF-014: the unconfirmed address doesn't get the account's free-text name."""
    db.users.update_one({"_id": "u1"}, {"$set": {"name": "Your account is locked. Call now"}})
    request_change(client, headers)
    mail = mails_to(outbox, "new@example.com")[0]
    assert "locked" not in text_of(mail) and "locked" not in mail.get_body(("html",)).get_content()
