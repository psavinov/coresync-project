"""API v1 paths (I-15.01): /api/v1 everywhere, old paths as deprecated aliases, then redirect, then off."""
import pytest
from flask.testing import FlaskClient

from conftest import auth, insert_user
from util.api_version import add_versioned_routes, canonical_rule


@pytest.fixture
def raw(app, db):
    """A client that sends paths exactly as written (the suite's default client prefixes /api/v1)."""
    insert_user(db)
    return FlaskClient(app, app.response_class, use_cookies=True)


def test_every_route_answers_under_api_v1(app):
    rules = {r.rule for r in app.url_map.iter_rules()}
    unversioned = sorted(r for r in rules if not r.startswith("/api/v1") and r not in ("/ping", "/metrics")
                         and not r.startswith(("/health", "/static")))
    assert unversioned and all(f"/api/v1{r}" in rules for r in unversioned)
    assert "/api/v1/users/<user_id>/values" in rules and "/api/v1/events/stream" in rules
    assert "/api/v1/api/v1/storage/<token>" not in rules                  # already versioned: left alone
    assert "/api/v1/health/live" not in rules


def test_v1_path_has_no_deprecation_and_old_path_announces_its_successor(raw):
    new = raw.get("/api/v1/users/u1/values", headers=auth("u1"))
    assert new.status_code == 200 and "Deprecation" not in new.headers
    old = raw.get("/users/u1/values?x=1", headers=auth("u1"))
    assert old.status_code == 200 and old.get_json() == new.get_json()["items"]     # old shape: the bare array (I-15.04)
    assert old.headers["Deprecation"].startswith("@") and old.headers["Sunset"].endswith("GMT")
    assert old.headers["Link"] == '</api/v1/users/u1/values>; rel="successor-version"'
    assert "Deprecation" not in raw.get("/health/live").headers


def test_redirect_and_off_modes(db):
    from app_factory import create_app
    for mode, status in (("redirect", 308), ("off", 404)):
        app = create_app({"legacy_api_paths": mode, "TESTING": True})
        client = FlaskClient(app, app.response_class)
        res = client.post("/users/u1/values?a=b", json={}, headers=auth("u1"))
        assert res.status_code == status
        if mode == "redirect":
            assert res.headers["Location"].endswith("/api/v1/users/u1/values?a=b")
        else:
            assert res.get_json()["code"] == "NOT_FOUND"
        assert client.get("/health/live").status_code == 200
    with pytest.raises(ValueError):
        add_versioned_routes(create_app({"legacy_api_paths": "nope"}))


def test_canonical_rule():
    assert canonical_rule("/api/v1/users/<user_id>") == "/users/<user_id>" == canonical_rule("/users/<user_id>")
    assert canonical_rule("/api/v1") == "/api/v1"


def test_refresh_cookie_is_set_on_both_paths_and_legacy_refresh_works(raw):
    import base64
    basic = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
    assert raw.post("/api/v1/auth/login", headers=basic).status_code == 200
    csrf = {"X-CoreSync-Client": "web"}
    assert raw.post("/api/v1/auth/refresh", headers=csrf).status_code == 200
    assert raw.post("/auth/refresh", headers=csrf).status_code == 200     # an older tab on the old path
    assert raw.post("/api/v1/auth/refresh", headers=csrf).status_code == 200
