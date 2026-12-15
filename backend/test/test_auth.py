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
                           return_value={"sub": "g-1", "email": "user@example.com", "email_verified": True}) as verify:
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
                           return_value={"sub": "g-1", "email": "user@example.com", "email_verified": False}):
        assert client.post("/auth/google", json={"credential": "x"}).status_code == 401


# ------------------------------------------------------------------- facebook (SF-004)

def test_facebook_login_route_is_removed(client, user):
    """The dormant /auth/fb endpoint lacked the pre-hijacking defence and login audit events; it no longer exists."""
    assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code in (404, 405)
