"""Re-authentication for sensitive actions (I-13.06)."""
import base64
import datetime
import time
from unittest import mock

import jwt

from auth import totp
from conftest import SECRET, auth, insert_user
from helpers import body

CSRF = {"X-CoreSync-Client": "web"}
BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}


def stale(user_id="u1"):
    return auth(user_id, auth_time=int(time.time()) - 3600)


def login(client):
    return body(client.post("/auth/login", headers=BASIC))["token"]


def age_session(db, minutes=30):
    db.sessions.update_many({}, {"$set": {"created_at": datetime.datetime.utcnow() - datetime.timedelta(minutes=minutes)}})


def bearer(token):
    return {"Authorization": f"Bearer {token}", **CSRF}


def test_sensitive_actions_need_a_recent_login(client, db, user):
    resp = client.patch("/users/u1", json={"email": "new@example.com"}, headers=stale())
    assert resp.status_code == 401 and resp.get_json()["code"] == "REAUTH_REQUIRED"
    assert client.patch("/users/u1", json={"name": "Still fine"}, headers=stale()).status_code == 200   # not sensitive
    # Typing the current password is itself a re-authentication.
    change = client.post("/users/u1/password", headers=stale(),
                         json={"current_password": "wrong", "new_password": "brand-New-passphrase-7"})
    assert change.get_json()["code"] == "WRONG_PASSWORD"
    assert client.delete("/users/u1", json={"password": "wrong"}, headers=stale()).get_json()["code"] == "WRONG_PASSWORD"


def test_google_only_accounts_must_reauthenticate_before_deleting(client, db):
    insert_user(db, password="x")
    db.users.update_one({"_id": "u1"}, {"$set": {"password": None}})
    resp = client.delete("/users/u1", json={"confirm_email": "user@example.com"}, headers=stale())
    assert resp.get_json()["code"] == "REAUTH_REQUIRED"


def test_reauth_with_password_refreshes_auth_time_for_this_session(client, db, user):
    login(client)
    age_session(db)
    old = body(client.post("/auth/refresh", headers=CSRF))["token"]
    resp = client.patch("/users/u1", json={"email": "new@example.com"}, headers=bearer(old))
    assert resp.get_json()["code"] == "REAUTH_REQUIRED"
    wrong = client.post("/auth/reauth", json={"password": "nope"}, headers=bearer(old))
    assert wrong.status_code == 400 and wrong.get_json()["code"] == "WRONG_PASSWORD"
    fresh = body(client.post("/auth/reauth", json={"password": "secret123"}, headers=bearer(old)))["token"]
    claims = jwt.decode(fresh, SECRET, algorithms=["HS256"], audience="coresync-api")
    assert abs(claims["auth_time"] - time.time()) < 5
    assert client.patch("/users/u1", json={"email": "new@example.com"}, headers=bearer(fresh)).status_code == 200
    # A refresh keeps the re-authentication time.
    again = body(client.post("/auth/refresh", headers=CSRF))["token"]
    assert jwt.decode(again, SECRET, algorithms=["HS256"], audience="coresync-api")["auth_time"] == claims["auth_time"]


def test_reauth_with_mfa_needs_the_code_too(client, db, user):
    secret = totp.generate_secret()
    from auth import mfa
    with client.application.app_context():
        enc = mfa.encrypt_secret(secret)
    db.users.update_one({"_id": "u1"}, {"$set": {"mfa": {"enabled": True, "secret": enc, "recovery": []}}})
    token = body(client.post("/auth/mfa", json={"mfa_token": body(client.post("/auth/login", headers=BASIC))["mfa_token"],
                                                "code": totp.hotp(secret, totp.step_at() - 1)}))["token"]
    assert client.post("/auth/reauth", json={"password": "secret123"}, headers=bearer(token)).get_json()["code"] == "MFA_REQUIRED"
    resp = client.post("/auth/reauth", json={"password": "secret123", "code": totp.hotp(secret, totp.step_at())},
                       headers=bearer(token))
    assert resp.status_code == 200 and body(resp)["token"]


def test_reauth_for_google_accounts_checks_the_same_email(client, db):
    insert_user(db, password="x")
    db.users.update_one({"_id": "u1"}, {"$set": {"password": None}})
    db.sessions.insert_one({"_id": "s1", "user_id": "u1", "created_at": datetime.datetime.utcnow(),
                            "expires_at": datetime.datetime.utcnow() + datetime.timedelta(days=1)})
    headers = {**auth("u1", sid="s1"), **CSRF}
    target = "google.oauth2.id_token.verify_oauth2_token"
    with mock.patch(target, return_value={"sub": "g-1", "email": "other@example.com", "email_verified": True}):
        assert client.post("/auth/reauth", json={"credential": "x"}, headers=headers).status_code == 401
    with mock.patch(target, return_value={"sub": "g-1", "email": "User@Example.com", "email_verified": True}):
        assert client.post("/auth/reauth", json={"credential": "x"}, headers=headers).status_code == 200
    assert db.sessions.find_one({"_id": "s1"})["reauth_at"]


def test_reauth_needs_a_session_and_the_web_client_header(client, db, user):
    assert client.post("/auth/reauth", json={"password": "secret123"}, headers=auth("u1")).status_code == 403
    assert client.post("/auth/reauth", json={"password": "secret123"}, headers={**auth("u1"), **CSRF}).status_code == 401
