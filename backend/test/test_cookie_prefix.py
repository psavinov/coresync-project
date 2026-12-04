"""The refresh cookie is `__Secure-` prefixed; pre-B-024 `cs_refresh` cookies migrate on refresh (B-024)."""
import base64
import datetime

import pytest

from auth import sessions
from auth.sessions import COOKIE_NAME, PLAIN_COOKIE_NAME
from conftest import COOKIE_PATH

CSRF = {"X-CoreSync-Client": "web"}
BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}


def set_cookies(resp, name):
    """Set-Cookie headers for `name` on the path the test requests use (I-15.01 sets /api/v1/auth and /auth)."""
    return [h for h in resp.headers.getlist("Set-Cookie") if h.startswith(f"{name}=") and f"Path={COOKIE_PATH}" in h]


def login_and_move_cookie_to_plain_name(client):
    """Log in, then present the session the way a pre-B-024 browser would: as `cs_refresh`."""
    assert client.post("/auth/login", headers=BASIC).status_code == 200
    value = client.get_cookie(COOKIE_NAME, path=COOKIE_PATH).value
    client.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)
    client.set_cookie(PLAIN_COOKIE_NAME, value, path=COOKIE_PATH)
    return value


def test_login_sets_the_prefixed_secure_cookie_only(client, user):
    resp = client.post("/auth/login", headers=BASIC)
    [header] = set_cookies(resp, COOKIE_NAME)
    assert COOKIE_NAME == "__Secure-cs_refresh" and "Secure" in header and "HttpOnly" in header
    assert not set_cookies(resp, PLAIN_COOKIE_NAME)


def test_old_cookie_is_read_then_replaced_by_the_prefixed_one(client, user):
    login_and_move_cookie_to_plain_name(client)
    resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 200
    assert set_cookies(resp, COOKIE_NAME)                                       # new name set
    [cleared] = set_cookies(resp, PLAIN_COOKIE_NAME)                            # old name cleared
    assert "Max-Age=0" in cleared or "Expires=Thu, 01 Jan 1970" in cleared
    assert client.get_cookie(PLAIN_COOKIE_NAME, path=COOKIE_PATH) is None
    assert client.post("/auth/refresh", headers=CSRF).status_code == 200      # keeps working on the new name


def test_old_cookie_is_ignored_after_the_cutoff(client, user, monkeypatch):
    login_and_move_cookie_to_plain_name(client)
    monkeypatch.setattr(sessions, "LEGACY_COOKIE_UNTIL", datetime.datetime(2000, 1, 1))
    assert client.post("/auth/refresh", headers=CSRF).status_code == 401


def test_prefixed_cookie_wins_over_a_planted_plain_one(client, user):
    assert client.post("/auth/login", headers=BASIC).status_code == 200
    client.set_cookie(PLAIN_COOKIE_NAME, "attacker-session.attacker-secret", path=COOKIE_PATH)
    resp = client.post("/auth/refresh", headers=CSRF)
    assert resp.status_code == 200
    assert client.get_cookie(PLAIN_COOKIE_NAME, path=COOKIE_PATH) is None


def test_logout_clears_both_names(client, user):
    login_and_move_cookie_to_plain_name(client)
    client.set_cookie(COOKIE_NAME, "x.y", path=COOKIE_PATH)
    resp = client.post("/auth/logout", headers=CSRF)
    assert resp.status_code in (200, 204)
    assert set_cookies(resp, COOKIE_NAME) and set_cookies(resp, PLAIN_COOKIE_NAME)


@pytest.fixture
def plain_http(app):
    app.config["cookie_secure"] = False
    yield app
    app.config["cookie_secure"] = True


def test_dev_mode_over_plain_http_keeps_the_unprefixed_name(client, user, plain_http):
    resp = client.post("/auth/login", headers=BASIC)
    assert set_cookies(resp, PLAIN_COOKIE_NAME) and not set_cookies(resp, COOKIE_NAME)
    assert client.post("/auth/refresh", headers=CSRF).status_code == 200
