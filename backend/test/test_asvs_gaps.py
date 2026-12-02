"""B-021 (Cache-Control: no-store on API responses) and B-022 (security event logging), from the I-13.15 ASVS pass."""
import logging


def test_api_responses_are_not_stored(client):
    assert client.get("/ping").headers["Cache-Control"] == "no-store"


def test_failed_login_is_logged(client, caplog):
    with caplog.at_level(logging.INFO, logger="coresync.security"):
        client.post("/auth/login", headers={"Authorization": "Basic bm9ib2R5QGV4YW1wbGUuY29tOnh4eHh4eHh4"})
    events = [getattr(r, "event", None) for r in caplog.records]
    assert "login_failed" in events


def _anonymous_requests():
    """(method, path) for every route that serves user data or admin views, with placeholders filled in."""
    from conftest import APP
    for rule in APP.url_map.iter_rules():
        if "<user_id>" not in rule.rule and "/admin/" not in rule.rule:
            continue
        path = rule.rule
        for arg in rule.arguments:
            path = path.replace(f"<{arg}>", "x1").replace(f"<path:{arg}>", "x1").replace(f"<int:{arg}>", "1")
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            yield method, path


def test_every_user_and_admin_route_requires_a_token(client):
    """ASVS V8.2.1 (I-13.15 review): no `/users/<user_id>/…` or admin route answers without a bearer token."""
    open_routes = []
    for method, path in _anonymous_requests():
        status = client.open(path, method=method, json={}).status_code
        if status != 401:
            open_routes.append(f"{method} {path} → {status}")
    assert not open_routes


def test_another_users_resources_are_refused(client, headers):
    """Path `user_id` ≠ token subject → 403 on every user route (the conftest token is for user `u1`)."""
    leaks = []
    for method, path in _anonymous_requests():
        if "/admin/" in path:
            continue
        status = client.open(path.replace("/users/x1", "/users/someone-else"), method=method, json={}, headers=headers).status_code
        if status != 403:
            leaks.append(f"{method} {path} → {status}")
    assert not leaks
