"""SF-031: account-state changes and limiter breaches write one `coresync.security` event each, without PII."""
import datetime
import logging
import re

import pytest

from conftest import auth

NEW = "brand-New-passphrase-7"


@pytest.fixture
def events(caplog):
    caplog.set_level(logging.INFO, logger="coresync.security")

    def got():
        return [(r.event, r.user, r.details) for r in caplog.records if r.name == "coresync.security"]
    return got


def names(events):
    return [e[0] for e in events()]


def assert_no_pii(events):
    blob = repr(events())
    assert "@" not in blob and "u1" not in blob and not re.search(r"\d+\.\d+\.\d+\.\d+", blob)


def sessions(db):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
    db.sessions.insert_many([
        {"_id": sid, "user_id": "u1", "created_at": now, "last_used_at": now, "expires_at": now + datetime.timedelta(days=7)}
        for sid in ("s-here", "s-phone")])
    return auth("u1", sid="s-here")


def test_password_change_event(client, db, user, events):
    headers = sessions(db)
    assert client.post("/users/u1/password", headers=headers,
                       json={"current_password": "secret123", "new_password": NEW}).status_code == 200
    assert "password_changed" in names(events)
    assert_no_pii(events)


def test_session_revoked_event(client, db, user, events):
    headers = sessions(db)
    assert client.delete("/users/u1/sessions/s-phone", headers=headers).status_code == 200
    assert [e for e in events() if e[0] == "session_revoked"][0][2] == {"current": False}
    assert_no_pii(events)


def test_password_reset_requested_and_completed(client, db, user, outbox, events):
    client.post("/auth/forgot", json={"email": "user@example.com"})
    token = re.search(r"reset-password\?token=([\w-]+)", outbox[0].get_body(("plain",)).get_content()).group(1)
    client.post("/auth/reset", json={"token": token, "password": NEW})
    got = names(events)
    assert "password_reset_requested" in got and "password_reset_completed" in got and "sessions_revoked_all" in got
    assert_no_pii(events)


def test_email_change_events(client, db, user, headers, outbox, events):
    db.users.update_one({"_id": "u1"}, {"$set": {"email_verified": True}})
    client.patch("/users/u1", headers=headers, json={"email": "new@example.com"})
    assert "email_change_requested" in names(events)
    token = re.search(r"/confirm-email\?token=([\w-]+)",
                      next(m for m in outbox if m["To"] == "new@example.com").get_body(("plain",)).get_content()).group(1)
    client.post("/auth/email-change/confirm", json={"token": token})
    assert "email_change_confirmed" in names(events)
    client.patch("/users/u1", headers=headers, json={"email": "other@example.com"})
    assert client.delete("/users/u1/pending-email", headers=headers).status_code == 200
    assert "email_change_reverted" in names(events)
    assert_no_pii(events)


def test_account_deleted_event(client, db, user, headers, events):
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert "account_deleted" in names(events)
    assert_no_pii(events)


def test_rate_limited_event_names_the_limiter_only(app, client, db, user, headers, events, monkeypatch):
    from util.rate_limit import EXTENSION_KEY, RateLimiter
    monkeypatch.setitem(app.config, "RATELIMIT_ENABLED", True)
    monkeypatch.setitem(app.extensions, EXTENSION_KEY, RateLimiter())
    codes = [client.get("/users/u1/export", headers=headers).status_code for _ in range(4)]
    assert codes[-1] == 429
    limited = [e for e in events() if e[0] == "rate_limited"]
    assert len(limited) == 1 and limited[0][2]["scope"]
    assert_no_pii(events)
