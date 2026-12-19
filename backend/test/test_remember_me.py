"""'Remember me' on login (I-05.22): unticked = browser-session cookie + short server-side lifetime."""
import base64
import datetime
from unittest import mock

import pytest

from auth.sessions import COOKIE_NAME
from conftest import COOKIE_PATH, auth, insert_user
from helpers import body
from test_mfa import code_for, enrol
from test_passkeys import SoftAuthenticator, enroll, relying_party, sign_in  # noqa: F401  (autouse fixture)

pytestmark = pytest.mark.usefixtures("bus")

CSRF = {"X-CoreSync-Client": "web"}
BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}


def cookie_headers(resp):
    return [h for h in resp.headers.getlist("Set-Cookie") if h.startswith(f"{COOKIE_NAME}=") and f"Path={COOKIE_PATH}" in h]


def is_session_cookie(header):
    attrs = {part.strip().split("=")[0].lower() for part in header.split(";")}
    return "max-age" not in attrs and "expires" not in attrs


def hours_left(db):
    session = db.sessions.find_one({})
    return (session["expires_at"] - session["created_at"]).total_seconds() / 3600


def test_unticked_login_gets_a_browser_session_cookie_and_a_short_session(client, db, user):
    resp = client.post("/auth/login", headers=BASIC, json={"remember": False})
    assert resp.status_code == 200 and body(resp)["token"]
    [header] = cookie_headers(resp)
    assert is_session_cookie(header) and "HttpOnly" in header and "Secure" in header
    assert db.sessions.find_one({})["persistent"] is False
    assert hours_left(db) == 12


@pytest.mark.parametrize("payload", [None, {"remember": True}, {}, {"remember": "no"}])
def test_ticked_or_omitted_keeps_the_long_persistent_session(client, db, user, payload):
    resp = client.post("/auth/login", headers=BASIC, **({} if payload is None else {"json": payload}))
    [header] = cookie_headers(resp)
    assert not is_session_cookie(header)
    assert 167 * 3600 < int(header.split("Max-Age=")[1].split(";")[0]) <= 168 * 3600
    assert "persistent" not in db.sessions.find_one({}) and hours_left(db) == 168


def test_refresh_keeps_the_cookie_kind(client, db, user):
    client.post("/auth/login", headers=BASIC, json={"remember": False})
    resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 200
    [header] = cookie_headers(resp)
    assert is_session_cookie(header)
    assert hours_left(db) == 12                                    # refresh never extends it


def test_short_session_ends_after_its_lifetime(client, db, user):
    client.post("/auth/login", headers=BASIC, json={"remember": False})
    db.sessions.update_one({}, {"$set": {"expires_at": datetime.datetime.utcnow() - datetime.timedelta(seconds=1)}})
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401


def test_short_lifetime_is_configurable(app, client, db, user, monkeypatch):
    monkeypatch.setitem(app.config, "session_short_max_age_hours", 2)
    client.post("/auth/login", headers=BASIC, json={"remember": False})
    assert hours_left(db) == 2


@pytest.mark.parametrize("remember", [False, True])
def test_choice_survives_the_mfa_step_and_cant_be_changed_there(client, db, user, remember):
    secret, _ = enrol(client)
    first = body(client.post("/auth/login", headers=BASIC, json={"remember": remember}))
    assert first["mfa_required"]
    db.sessions.delete_many({})
    done = client.post("/auth/mfa", json={"mfa_token": first["mfa_token"], "code": code_for(secret, 1),
                                          "remember": not remember})
    assert done.status_code == 200
    [header] = cookie_headers(done)
    assert is_session_cookie(header) is (not remember)
    assert hours_left(db) == (168 if remember else 12)


def test_google_login_honours_the_choice(client, db):
    insert_user(db, email_verified=True)
    with mock.patch("auth.auth_controller.id_token.verify_oauth2_token",
                    return_value={"sub": "g-1", "email": "user@example.com", "email_verified": True}):
        resp = client.post("/auth/google", json={"credential": "abc", "remember": False})
    assert resp.status_code == 200
    assert is_session_cookie(cookie_headers(resp)[0]) and hours_left(db) == 12


def test_passkey_login_honours_the_choice(client, db):
    insert_user(db, user_id="u1", email="ann@example.com", name="Ann")
    authenticator = SoftAuthenticator()
    assert enroll(client, auth("u1"), authenticator).status_code == 201
    start = client.post("/auth/passkey/options").get_json()
    resp = client.post("/auth/passkey", json={"state": start["state"], "remember": False,
                                              "credential": authenticator.get(start["options"], sign_count=1)})
    assert resp.status_code == 200
    assert is_session_cookie(cookie_headers(resp)[0]) and hours_left(db) == 12
    db.sessions.delete_many({})
    assert sign_in(client, authenticator, sign_count=2).status_code == 200      # omitted: remembered
    assert hours_left(db) == 168


def test_native_apps_always_get_the_long_session(client, db, user):
    resp = client.post("/api/v1/auth/token", headers=BASIC,
                       json={"client": "ios", "grant_type": "password", "remember": False})
    assert resp.status_code == 200 and body(resp)["refresh_token"]
    assert "persistent" not in db.sessions.find_one({}) and hours_left(db) == 168
