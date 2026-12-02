import base64
from unittest import mock

import jwt
import pytest

import auth.auth_controller as auth_controller
from conftest import APP, SECRET
from helpers import body


def basic(email, password):
    raw = base64.b64encode(f"{email}:{password}".encode()).decode()
    return {"Authorization": f"Basic {raw}"}


# ---------------------------------------------------------------------- login

def test_login_success_returns_user_and_valid_token(client, user):
    resp = client.post("/auth/login", headers=basic("user@example.com", "secret123"))
    assert resp.status_code == 200
    data = body(resp)
    assert data["_id"] == "u1"
    assert "password" not in data
    claims = jwt.decode(data["token"], SECRET, algorithms=["HS256"], audience="coresync-api")
    assert claims["sub"] == "u1" and claims["iss"] == "VGF"


def test_login_wrong_password(client, user):
    resp = client.post("/auth/login", headers=basic("user@example.com", "nope"))
    assert resp.status_code == 401
    assert body(resp)["message"] == "Invalid credentials."


def test_login_unknown_email(client, user):
    resp = client.post("/auth/login", headers=basic("ghost@example.com", "secret123"))
    assert resp.status_code == 401


def test_login_without_credentials_returns_401(client, user):
    resp = client.post("/auth/login")
    assert resp.status_code == 401


def test_login_email_is_case_insensitive(client, user):
    resp = client.post("/auth/login", headers=basic("USER@example.com", "secret123"))
    assert resp.status_code == 200


# --------------------------------------------------------------------- google

@pytest.fixture
def google_ok():
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                           return_value={"email": "user@example.com", "email_verified": True}) as verify:
        yield verify


def test_google_login_existing_user(client, user, google_ok, db):
    resp = client.post("/auth/google", json={"credential": "id-token"})
    assert resp.status_code == 200
    assert body(resp)["_id"] == "u1"
    assert db.users.find_one({"_id": "u1"})["source"] == "google"
    assert google_ok.call_args.args[0] == "id-token"
    assert google_ok.call_args.args[2] == APP.config["google_client_id"]


def test_google_login_unknown_user_404(client, db, google_ok):
    resp = client.post("/auth/google", json={"credential": "id-token"})
    assert resp.status_code == 404


def test_google_login_content_type_is_json(client, user, google_ok):
    resp = client.post("/auth/google", json={"credential": "id-token"})
    assert resp.content_type.startswith("application/json")


def test_google_login_invalid_credential_401(client, user):
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token", side_effect=ValueError("bad")):
        assert client.post("/auth/google", json={"credential": "x"}).status_code == 401


def test_google_login_requires_verified_email(client, user):
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                           return_value={"email": "user@example.com", "email_verified": False}):
        assert client.post("/auth/google", json={"credential": "x"}).status_code == 401


# ------------------------------------------------------------------- facebook

FB_APP_ID = "1234"


@pytest.fixture
def fb_config(app, monkeypatch):
    monkeypatch.setitem(app.config, "facebook_app_id", FB_APP_ID)
    monkeypatch.setitem(app.config, "facebook_app_secret", "fb-secret")


def _resp(status, payload):
    r = mock.Mock(status_code=status)
    r.json.return_value = payload
    return r


def _fb(me_status=200, me=None, debug=None, debug_status=200):
    """Mock Graph API: /debug_token then /me."""
    debug = {"data": {"is_valid": True, "app_id": FB_APP_ID}} if debug is None else debug

    def get(url, params=None, timeout=None):
        assert timeout, "Graph API calls must use a timeout"
        if url.endswith("/debug_token"):
            assert params["input_token"] == "fbtok"
            assert params["access_token"] == f"{FB_APP_ID}|fb-secret"
            return _resp(debug_status, debug)
        assert url.endswith("/me") and "access_token" not in url
        return _resp(me_status, me if me is not None else {"email": "user@example.com", "name": "T"})
    return mock.patch.object(auth_controller.http_requests, "get", side_effect=get)


def test_fb_login_existing_user(client, user, db, fb_config):
    with _fb():
        resp = client.post("/auth/fb", json={"access_token": "fbtok"})
    assert resp.status_code == 200
    assert db.users.find_one({"_id": "u1"})["source"] == "facebook"


def test_fb_login_not_configured_503(client, user):
    assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 503


def test_fb_login_requires_token(client, user, fb_config):
    assert client.post("/auth/fb", json={}).status_code == 400


def test_fb_login_invalid_token(client, user, fb_config):
    with _fb(debug_status=400, debug={}):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 401


def test_fb_login_token_for_another_app_rejected(client, user, fb_config):
    with _fb(debug={"data": {"is_valid": True, "app_id": "someone-elses-app"}}):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 401


def test_fb_login_me_failure(client, user, fb_config):
    with _fb(me_status=400, me={}):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 401


def test_fb_login_unknown_user(client, db, fb_config):
    with _fb(me={"email": "ghost@example.com"}):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 404


def test_fb_login_without_email_permission(client, user, fb_config):
    with _fb(me={"name": "no email"}):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 400


def test_fb_graph_api_down_503(client, user, fb_config):
    import requests
    with mock.patch.object(auth_controller.http_requests, "get", side_effect=requests.ConnectionError()):
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 503
