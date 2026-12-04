"""API security headers (plans/11 I-13.01)."""
import pytest

from app_factory import create_app
from util.security_headers import HSTS_VALUE, STATIC_HEADERS


@pytest.mark.parametrize("path, method", [("/ping", "get"), ("/health/live", "get"),
                                          ("/users/u1/values", "get"), ("/nope", "get"), ("/auth/login", "post")])
def test_headers_on_every_response(client, path, method):
    resp = getattr(client, method)(path)
    for name, value in STATIC_HEADERS.items():
        assert resp.headers[name] == value
    assert "Strict-Transport-Security" not in resp.headers      # plain http


def test_hsts_only_over_https_outside_dev(db):
    app = create_app({"TESTING": True})
    resp = app.test_client().get("/ping", base_url="https://api.example.com")
    assert resp.headers["Strict-Transport-Security"] == HSTS_VALUE


def test_no_hsts_in_dev_mode(db):
    app = create_app({"TESTING": True, "dev_mode": True})
    resp = app.test_client().get("/ping", base_url="https://localhost")
    assert "Strict-Transport-Security" not in resp.headers


def test_hsts_behind_proxy_with_trust_proxy(db):
    app = create_app({"TESTING": True, "trust_proxy": True})
    resp = app.test_client().get("/ping", headers={"X-Forwarded-Proto": "https"})
    assert resp.headers["Strict-Transport-Security"] == HSTS_VALUE


def test_permissions_policy_lists_only_recognised_features():
    # B-031: browsers log "Unrecognized feature" for retired Privacy Sandbox features on every response.
    policy = STATIC_HEADERS["Permissions-Policy"]
    assert "interest-cohort" not in policy and "browsing-topics" not in policy
    assert "geolocation=()" in policy and "camera=()" in policy
