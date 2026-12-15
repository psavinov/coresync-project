"""httpOnly refresh-cookie sessions (plans/03-cookie-session-plan.md)."""
import base64
import datetime
from unittest import mock

import jwt
import pytest

import auth.auth_controller as auth_controller
import config
import controller.user_controller as user_controller
from auth.sessions import COOKIE_NAME, _hash
from conftest import COOKIE_PATH
from conftest import APP, SECRET, insert_user
from helpers import body

CSRF = {"X-CoreSync-Client": "web"}
BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}


def login(client):
    resp = client.post("/auth/login", headers=BASIC)
    assert resp.status_code == 200
    return resp


def refresh_cookie(client):
    cookie = client.get_cookie(COOKIE_NAME, path=COOKIE_PATH)
    return cookie.value if cookie else None


def set_refresh_cookie(client, value):
    client.set_cookie(COOKIE_NAME, value, path=COOKIE_PATH)


def set_cookie_headers(resp):
    return [h for h in resp.headers.getlist("Set-Cookie") if h.startswith(f"{COOKIE_NAME}=") and f"Path={COOKIE_PATH}" in h]


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------ login

def test_login_sets_hardened_refresh_cookie(client, db, user):
    resp = login(client)
    [header] = set_cookie_headers(resp)
    attrs = {part.strip().split("=")[0].lower() for part in header.split(";")}
    assert {"httponly", "secure", "path", "max-age", "samesite"} <= attrs
    assert f"Path={COOKIE_PATH}" in header and "SameSite=Lax" in header
    paths = {h.split("Path=")[1].split(";")[0] for h in resp.headers.getlist("Set-Cookie") if h.startswith(COOKIE_NAME)}
    assert paths == {"/api/v1/auth", "/auth"}          # I-15.01: both while the old paths are aliases
    max_age = int(header.split("Max-Age=")[1].split(";")[0])
    assert 167 * 3600 < max_age <= 168 * 3600


def test_login_stores_only_a_hash_of_the_secret(client, db, user):
    login(client)
    session_id, secret = refresh_cookie(client).split(".", 1)
    stored = db.sessions.find_one({"_id": session_id})
    assert stored["user_id"] == "u1"
    assert stored["current_hash"] == _hash(secret)
    assert secret not in str(stored)


def test_access_token_is_short_lived_and_bound_to_the_session(client, db, user):
    token = body(login(client))["token"]
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], audience="coresync-api")
    assert claims["exp"] - claims["iat"] == 15 * 60
    assert claims["sid"] == refresh_cookie(client).split(".")[0]


def test_signup_starts_a_cookie_session(client, db):
    with mock.patch.object(user_controller, "check_human", return_value=None):
        resp = client.post("/users", json={"date_of_birth": "1990-06-01", "name": "N", "email": "n@example.com", "password": "s3cure-Pa55word",
                                           "agreed_with_terms": True, "subscribed_to_news": False, "altcha": "payload"})
    assert resp.status_code == 200 and set_cookie_headers(resp)
    assert db.sessions.count_documents({"user_id": body(resp)["_id"]}) == 1


# ---------------------------------------------------------------- refresh

def test_refresh_requires_the_csrf_header(client, db, user):
    login(client)
    assert client.post("/auth/refresh").status_code == 403


def test_refresh_rejects_foreign_origins(client, db, user):
    login(client)
    resp = client.post("/auth/refresh", headers={**CSRF, "Origin": "https://evil.example"})
    assert resp.status_code == 403


def test_refresh_without_cookie_is_401(client, db, user):
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401


def test_bearer_token_alone_cannot_refresh(client, db, user):
    from conftest import auth
    assert client.post("/auth/refresh", headers={**CSRF, **auth("u1")}).status_code == 401


def test_refresh_rotates_the_cookie_and_keeps_auth_time(client, db, user):
    first_token = body(login(client))["token"]
    first_cookie = refresh_cookie(client)
    resp = client.post("/auth/refresh", headers={**CSRF, "Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.headers["Access-Control-Allow-Credentials"] == "true"
    second_cookie = refresh_cookie(client)
    assert second_cookie != first_cookie and second_cookie.split(".")[0] == first_cookie.split(".")[0]
    first, second = (jwt.decode(t, SECRET, algorithms=["HS256"], audience="coresync-api") for t in (first_token, body(resp)["token"]))
    assert second["auth_time"] == first["auth_time"] and second["sid"] == first["sid"]


def test_replayed_refresh_cookie_revokes_the_session(client, db, user):
    login(client)
    stolen = refresh_cookie(client)
    assert client.post("/auth/refresh", headers=CSRF).status_code == 200
    db.sessions.update_one({}, {"$set": {"rotated_at": datetime.datetime.utcnow() - datetime.timedelta(minutes=5)}})

    legit = refresh_cookie(client)
    set_refresh_cookie(client, stolen)
    replay = client.post("/auth/refresh", headers=CSRF)
    assert replay.status_code == 401 and "revoked" in body(replay)["message"]
    assert db.sessions.count_documents({}) == 0
    set_refresh_cookie(client, legit)
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401  # the whole session is gone


def test_previous_cookie_is_accepted_during_the_grace_period(client, db, user):
    login(client)
    old = refresh_cookie(client)
    client.post("/auth/refresh", headers=CSRF)
    set_refresh_cookie(client, old)  # second tab, same moment
    resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 200
    assert set_cookie_headers(resp) == []  # the other tab's response already set the new cookie


def test_garbage_cookie_revokes_nothing_but_is_rejected(client, db, user):
    login(client)
    session_id = refresh_cookie(client).split(".")[0]
    set_refresh_cookie(client, f"{session_id}.not-the-secret")
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401
    set_refresh_cookie(client, "malformed")
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401


def test_lost_rotation_race_does_not_issue_an_unsaved_cookie(client, db, user):
    login(client)
    update = mock.Mock(return_value=mock.Mock(modified_count=0))
    with mock.patch.object(type(db.sessions), "update_one", update):
        resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 200 and set_cookie_headers(resp) == []


def test_expired_session_is_rejected_and_cookie_cleared(client, db, user):
    login(client)
    db.sessions.update_one({}, {"$set": {"expires_at": datetime.datetime.utcnow() - datetime.timedelta(seconds=1)}})
    resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 401
    assert any("Max-Age=0" in h or "expires=Thu, 01 Jan 1970" in h for h in set_cookie_headers(resp))
    assert db.sessions.count_documents({}) == 0


def test_refresh_for_deleted_user_is_401(client, db, user):
    login(client)
    db.users.delete_one({"_id": "u1"})
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401
    assert db.sessions.count_documents({}) == 0


# ----------------------------------------------------------------- logout

def test_logout_ends_this_session_immediately(client, db, user):
    token = body(login(client))["token"]
    assert client.get("/users/u1/values", headers=bearer(token)).status_code == 200
    assert client.post("/auth/logout").status_code == 403  # CSRF header required
    resp = client.post("/auth/logout", headers=CSRF)
    assert resp.status_code == 200 and set_cookie_headers(resp)
    assert db.sessions.count_documents({}) == 0
    assert client.get("/users/u1/values", headers=bearer(token)).status_code == 401
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401


def test_logout_without_session_is_harmless(client, db):
    assert client.post("/auth/logout", headers=CSRF).status_code == 200


def test_logout_all_ends_every_device(client, app, db, user):
    laptop, phone = client, app.test_client()
    token = body(login(laptop))["token"]
    login(phone)
    assert db.sessions.count_documents({"user_id": "u1"}) == 2
    resp = laptop.post("/auth/logout-all", headers={**CSRF, **bearer(token)})
    assert resp.status_code == 200
    assert db.sessions.count_documents({}) == 0
    assert db.users.find_one({"_id": "u1"})["token_version"] == 1
    assert phone.post("/auth/refresh", headers=CSRF).status_code == 401


def test_logout_all_requires_authentication(client, db, user):
    assert client.post("/auth/logout-all", headers=CSRF).status_code == 401


# ------------------------------------------------------ revocation hooks

def test_google_takeover_revokes_existing_sessions(client, app, db):
    insert_user(db, email_verified=False)
    attacker = app.test_client()
    login(attacker)
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                           return_value={"sub": "g-1", "email": "user@example.com", "email_verified": True}):
        assert client.post("/auth/google", json={"credential": "c"}).status_code == 200
    assert attacker.post("/auth/refresh", headers=CSRF).status_code == 401
    assert db.sessions.count_documents({"user_id": "u1"}) == 1  # only the Google session


def test_deleting_the_account_removes_sessions(client, db, user):
    token = body(login(client))["token"]
    assert client.delete("/users/u1", headers=bearer(token), json={"password": "secret123"}).status_code == 200
    assert db.sessions.count_documents({}) == 0


def test_session_indexes(client, db, user):
    login(client)
    indexes = db.sessions.index_information()
    ttl = [i for i in indexes.values() if "expireAfterSeconds" in i]
    assert ttl and ttl[0]["key"] == [("expires_at", 1)]


# ----------------------------------------------------------------- config

PROD = {"SECRET_KEY": "x" * 40, "CORS_ORIGINS": "https://coresync.me"}


def test_cookie_defaults():
    prod = config.load_config(PROD)
    dev = config.load_config({"DEV_MODE": "true"})
    assert prod["cookie_secure"] is True and prod["cookie_samesite"] == "Lax"
    assert dev["cookie_secure"] is False


@pytest.mark.parametrize("env, match", [
    ({"COOKIE_SAMESITE": "sometimes"}, "Lax, Strict or None"),
    ({"COOKIE_SAMESITE": "none", "COOKIE_SECURE": "false"}, "requires COOKIE_SECURE"),
])
def test_cookie_config_validation(env, match):
    with pytest.raises(config.ConfigError, match=match):
        config.load_config({**PROD, **env})


def test_insecure_cookie_outside_dev_warns(caplog):
    import logging
    with caplog.at_level(logging.WARNING):
        config.load_config({**PROD, "COOKIE_SECURE": "false"})
    assert "COOKIE_SECURE is off" in caplog.text


def test_cors_allows_the_csrf_header(client):
    resp = client.options("/auth/refresh", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "x-coresync-client, x-timezone"})
    allowed = resp.headers.get("Access-Control-Allow-Headers", "").lower()
    assert "x-coresync-client" in allowed and "x-timezone" in allowed
    assert resp.headers["Access-Control-Allow-Credentials"] == "true"


def test_app_config_has_short_access_tokens():
    assert APP.config["access_token_minutes"] == 15


# ----------------------------------------------------------------- Clear-Site-Data (B-029)

def test_logout_asks_the_browser_to_clear_the_api_origin(client, db, user):
    login(client)
    resp = client.post("/auth/logout", headers=CSRF)
    assert resp.headers["Clear-Site-Data"] == '"cache", "storage"'
    assert set_cookie_headers(resp)                      # the refresh cookie is still cleared by name


def test_logout_all_asks_the_browser_to_clear_the_api_origin(client, db, user):
    token = body(login(client))["token"]
    resp = client.post("/auth/logout-all", headers={**CSRF, **bearer(token)})
    assert resp.headers["Clear-Site-Data"] == '"cache", "storage"'


def test_refused_logout_clears_nothing(client, db, user):
    assert "Clear-Site-Data" not in client.post("/auth/logout").headers               # no CSRF header → 403
    assert "Clear-Site-Data" not in client.post("/auth/logout-all", headers=CSRF).headers   # no token → 401
