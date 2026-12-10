"""API and auth metrics (OB-03): what is counted, and that nothing user-specific becomes a label."""
import base64
import datetime
from types import SimpleNamespace

import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app
from conftest import insert_user


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def metrics_app(**config):
    return create_app({"TESTING": True, "metrics_enabled": True, **config})


def scrape(client):
    return client.get("/metrics").get_data(as_text=True)

def test_http_histogram_uses_status_class_and_the_canonical_route(db):
    client = metrics_app().test_client()
    client.get("/api/v1/users/u1/values")          # versioned path
    client.get("/users/u1/values")                 # legacy alias: the same series
    client.get("/nothing/here")
    body = scrape(client)
    assert 'coresync_http_request_duration_seconds_count{method="GET",service="api",status_class="4xx",' \
           'url_rule="/users/<user_id>/values"} 2.0' in body
    assert 'url_rule="unmatched"' in body and "/api/v1/users" not in body
    assert 'coresync_http_request_total{method="GET",service="api",status="401"} 2.0' in body   # exact status kept
    assert body.count("coresync_http_request_duration_seconds_bucket{") == 2 * 11             # 10 buckets + Inf


def test_in_flight_gauge_counts_a_running_request_and_returns_to_zero(db):
    app = metrics_app()
    seen = []

    @app.route("/slow-probe")
    def slow_probe():
        seen.append(scrape(app.test_client()))     # a nested request is in flight too, but the outer one counts
        return "ok"

    client = app.test_client()
    client.get("/slow-probe")
    assert 'coresync_http_requests_in_flight{service="api"} 1.0' in seen[0]
    assert 'coresync_http_requests_in_flight{service="api"} 0.0' in scrape(client)


def test_events_stream_and_health_are_not_counted(db):
    client = metrics_app().test_client()
    client.get("/health/live")
    client.get("/api/v1/events/stream")
    body = scrape(client)
    assert "/health" not in body and "events/stream" not in body


def test_unhandled_exception_counts_once_as_exception_and_once_as_5xx(db):
    app = metrics_app()

    @app.route("/boom")
    def boom():
        raise KeyError("secret-key-name")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    client = app.test_client()
    assert client.get("/boom").status_code == 500
    body = scrape(client)
    assert 'coresync_http_exceptions_total{exception="KeyError",service="api"} 1.0' in body
    assert 'coresync_http_request_total{method="GET",service="api",status="500"} 1.0' in body
    assert "secret-key-name" not in body


def test_rate_limit_hits_are_counted_per_named_limiter(db):
    insert_user(db)
    app = metrics_app(RATELIMIT_ENABLED=True)
    client = app.test_client()
    statuses = [client.post("/auth/login").status_code for _ in range(11)]
    assert statuses[-1] == 429
    body = scrape(client)
    assert 'coresync_rate_limit_hits_total{limiter="login"} 1.0' in body
    assert "127.0.0.1" not in body


def test_redis_outage_counts_the_fail_open_branches(registry, caplog):
    from util.rate_limit import RedisRateLimiter

    class Down:
        def pipeline(self):
            raise ConnectionError("redis down")

        def delete(self, *args):
            raise ConnectionError("redis down")

    limiter = RedisRateLimiter(Down())
    assert limiter.hit(("k",), 1, 10) == 0
    assert limiter.blocked(("k",), 1, 10) == 0
    limiter.reset(("k",))
    assert value(registry, "coresync_rate_limiter_fail_open_total", op="check") == 2
    assert value(registry, "coresync_rate_limiter_fail_open_total", op="reset") == 1
    assert value(registry, "coresync_redis_errors_total", component="rate_limit") == 3


def test_auth_attempts_by_method_and_outcome(client, db, user, registry):
    ok = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
    bad = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:wrong-password").decode()}
    assert client.post("/auth/login", headers=ok).status_code == 200
    assert client.post("/auth/login", headers=bad).status_code == 401
    assert value(registry, "coresync_auth_attempts_total", method="password", outcome="success") == 1
    assert value(registry, "coresync_auth_attempts_total", method="password", outcome="failure") == 1
    assert value(registry, "coresync_security_events_total", event="login_failed") == 1


def test_mfa_second_step_counts_as_mfa_method(registry):
    from util.logging_setup import _count_auth_attempt
    _count_auth_attempt("login_succeeded", {"method": "password", "mfa": "totp"})
    _count_auth_attempt("login_failed", {"method": "password", "reason": "mfa_recovery"})
    _count_auth_attempt("mfa_throttled", {})
    assert value(registry, "coresync_auth_attempts_total", method="mfa_totp", outcome="success") == 1
    assert value(registry, "coresync_auth_attempts_total", method="mfa_recovery", outcome="failure") == 1
    assert value(registry, "coresync_auth_attempts_total", method="mfa_totp", outcome="throttled") == 1


def test_replayed_refresh_token_is_a_security_event(client, db, user, registry):
    import auth.sessions as sessions
    import test_cookie_sessions as cs
    cs.login(client)
    stolen = cs.refresh_cookie(client)
    assert client.post("/auth/refresh", headers=cs.CSRF).status_code == 200
    db.sessions.update_one({}, {"$set": {"rotated_at": datetime.datetime.utcnow() - datetime.timedelta(minutes=5)}})
    cs.set_refresh_cookie(client, stolen)
    assert client.post("/auth/refresh", headers=cs.CSRF).status_code == 401
    assert value(registry, "coresync_security_events_total", event="refresh_token_reused") == 1
    assert sessions  # imported for the module under test


def test_gunicorn_hooks_publish_workers_and_aborts(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("gconf2", Path(__file__).parent.parent / "src" / "gunicorn.conf.py")
    gconf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gconf)
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(tmp_path))
    registry = CollectorRegistry()
    server = SimpleNamespace(app=SimpleNamespace(app_uri="events_app:app"),
                             cfg=SimpleNamespace(workers=1, threads=1, worker_connections=2000,
                                                 worker_class_str="gevent"))
    try:
        gconf.when_ready(server)
        metrics.bind(registry, service="events")        # the worker process binds its own registry at app start
        gconf.worker_abort(SimpleNamespace(pid=1))
        assert value(registry, "coresync_gunicorn_worker_aborts_total", service="events") == 1
        assert gconf._service(server) == "events"
        assert gconf._service(SimpleNamespace(app=SimpleNamespace(app_uri="main:app"))) == "api"
    finally:
        metrics.unbind()


