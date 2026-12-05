"""Refresh tokens in the body for native apps: POST /api/v1/auth/token (I-15.09)."""
import base64
import datetime
from unittest import mock

import pytest

import auth.auth_controller as auth_controller
from auth.sessions import COOKIE_NAME, ROTATION_GRACE, _hash
from conftest import COOKIE_PATH
from helpers import body
from test_mfa import code_for, enrol

BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
TOKEN = "/api/v1/auth/token"


@pytest.fixture(autouse=True)
def bus(app):
    from util.pubsub import InProcessPubSub, set_pubsub
    set_pubsub(app, InProcessPubSub())
    yield
    set_pubsub(app, None)


def sign_in(client, client_name="ios"):
    resp = client.post(TOKEN, headers=BASIC, json={"client": client_name, "grant_type": "password"})
    assert resp.status_code == 200, resp.get_json()
    return resp


def refresh(client, token, **extra):
    return client.post(TOKEN, json={"client": "ios", "grant_type": "refresh_token", "refresh_token": token}, **extra)


def no_cookie(resp):
    return not any(h.startswith(COOKIE_NAME) for h in resp.headers.getlist("Set-Cookie"))


def test_password_grant_returns_the_refresh_token_in_the_body_and_no_cookie(client, db, user):
    resp = sign_in(client)
    data = body(resp)
    assert data["token"] and data["refresh_token"] and data["refresh_expires_at"]
    assert no_cookie(resp) and resp.headers["Cache-Control"] == "no-store"
    session_id, secret = data["refresh_token"].split(".", 1)
    session = db.sessions.find_one({"_id": session_id})
    assert session["client"] == "ios" and session["current_hash"] == _hash(secret)    # only the hash is stored
    # The access token works like the browser's.
    assert client.get("/users/u1/values", headers={"Authorization": f"Bearer {data['token']}"}).status_code == 200


def test_refresh_rotates_and_a_reused_token_revokes_the_session(client, db, user):
    first = body(sign_in(client))["refresh_token"]
    second_resp = refresh(client, first)
    assert second_resp.status_code == 200 and no_cookie(second_resp)
    second = body(second_resp)["refresh_token"]
    assert second != first and body(second_resp)["token"]
    third = body(refresh(client, second))["refresh_token"]

    session_id = first.split(".")[0]
    db.sessions.update_one({"_id": session_id}, {"$set": {"rotated_at": datetime.datetime(2020, 1, 1)}})
    replay = refresh(client, first)                     # stolen, long-rotated token
    assert replay.status_code == 401
    assert db.sessions.find_one({"_id": session_id}) is None            # the whole session is gone
    assert refresh(client, third).status_code == 401                    # including for the legitimate app


def test_a_retry_after_a_lost_response_gets_a_new_token(client, db, user):
    first = body(sign_in(client))["refresh_token"]
    lost = body(refresh(client, first))["refresh_token"]                 # the app never saw this answer
    retry = refresh(client, first)                                      # within ROTATION_GRACE
    assert retry.status_code == 200
    kept = body(retry)["refresh_token"]
    assert kept not in (first, lost)
    assert refresh(client, kept).status_code == 200                      # the retried token keeps working
    assert ROTATION_GRACE <= datetime.timedelta(seconds=60)


def test_sessions_stay_on_their_transport(client, db, user):
    mobile = body(sign_in(client))["refresh_token"]
    client.set_cookie(COOKIE_NAME, mobile, path=COOKIE_PATH)            # mobile token sent as a cookie
    assert client.post("/api/v1/auth/refresh", headers={"X-CoreSync-Client": "web"}).status_code == 401
    client.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)

    web = client.post("/api/v1/auth/login", headers=BASIC)
    cookie = client.get_cookie(COOKIE_NAME, path=COOKIE_PATH).value
    assert web.status_code == 200 and "refresh_token" not in body(web)
    assert refresh(client, cookie).status_code == 401                    # browser cookie value sent in a body
    assert db.sessions.count_documents({}) == 2                          # neither was revoked by the mix-up


def test_no_csrf_header_needed_but_browser_origins_are_refused(client, user):
    resp = client.post(TOKEN, headers={**BASIC, "Origin": "https://evil.example"},
                       json={"client": "ios", "grant_type": "password"})
    assert resp.status_code == 403 and body(resp)["code"] == "ORIGIN_NOT_ALLOWED"
    ok = client.post(TOKEN, headers={**BASIC, "Origin": "capacitor://localhost"},
                     json={"client": "android", "grant_type": "password"})
    assert ok.status_code == 200


@pytest.mark.parametrize("payload", [{"grant_type": "password"}, {"client": "web", "grant_type": "password"},
                                     {"client": "ios"}, {"client": "ios", "grant_type": "client_credentials"}])
def test_bad_requests(client, user, payload):
    resp = client.post(TOKEN, headers=BASIC, json=payload)
    assert resp.status_code == 400 and body(resp)["code"] == "BAD_REQUEST"


def test_wrong_password_and_missing_token(client, user):
    bad = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:nope").decode()}
    resp = client.post(TOKEN, headers=bad, json={"client": "ios", "grant_type": "password"})
    assert resp.status_code == 401 and body(resp)["code"] == "INVALID_CREDENTIALS"
    assert refresh(client, None).status_code == 401
    assert refresh(client, "garbage").status_code == 401


def test_mfa_grant(client, db, user):
    secret, _ = enrol(client)
    challenge = client.post(TOKEN, headers=BASIC, json={"client": "ios", "grant_type": "password"})
    data = body(challenge)
    assert data["mfa_required"] and "refresh_token" not in data and db.sessions.count_documents({}) == 0
    done = client.post(TOKEN, json={"client": "ios", "grant_type": "mfa", "mfa_token": data["mfa_token"],
                                    "code": code_for(secret, 1)})   # the current one went to enrolment
    assert done.status_code == 200 and no_cookie(done)
    session = db.sessions.find_one({"_id": body(done)["refresh_token"].split(".")[0]})
    assert session["client"] == "ios" and session.get("mfa_at")


def test_google_grant(client, db, user):
    claims = {"email": "user@example.com", "email_verified": True, "sub": "g-1", "name": "Ann"}
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token", return_value=claims):
        resp = client.post(TOKEN, json={"client": "android", "grant_type": "google", "credential": "x"})
    assert resp.status_code == 200, body(resp)
    assert body(resp)["refresh_token"] and no_cookie(resp)
    assert db.sessions.find_one({})["client"] == "android"


def test_revoke_ends_only_that_session(client, db, user):
    phone = body(sign_in(client))["refresh_token"]
    tablet = body(sign_in(client, "android"))["refresh_token"]
    assert client.post(TOKEN + "/revoke", json={"refresh_token": phone.split(".")[0] + ".wrong"}).status_code == 200
    assert db.sessions.count_documents({}) == 2                          # a guessed secret ends nothing
    assert client.post(TOKEN + "/revoke", json={"refresh_token": phone}).status_code == 200
    assert refresh(client, phone).status_code == 401
    assert refresh(client, tablet).status_code == 200


def test_logout_everywhere_with_the_bearer_token_alone(client, db, user):
    data = body(sign_in(client))
    resp = client.post("/api/v1/auth/logout-all", headers={"Authorization": f"Bearer {data['token']}"})
    assert resp.status_code == 200
    assert db.sessions.count_documents({}) == 0
    # The cookie flow still needs the CSRF header.
    client.post("/api/v1/auth/login", headers=BASIC)
    assert client.post("/api/v1/auth/logout-all", headers={"Authorization": f"Bearer {data['token']}"}).status_code == 401


def test_the_spec_lists_the_endpoint(app):
    from api_docs import build_spec
    op = build_spec(app)["paths"]["/api/v1/auth/token"]["post"]
    assert "ORIGIN_NOT_ALLOWED" in op["x-error-codes"]["403"]
