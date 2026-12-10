"""Prometheus metrics (I-12.13)."""
import pytest

from app_factory import create_app
from config import ConfigError, load_config
from jobs.runtime import build_broker, metrics_enabled


def metrics_app(service="api", **config):
    return create_app({"TESTING": True, "metrics_enabled": True, **config}, service=service)


def test_off_by_default(client):
    assert client.get("/metrics").status_code == 404


def test_api_exports_red_metrics_per_endpoint(db):
    app = metrics_app()
    client = app.test_client()
    client.get("/health/live")                       # excluded from request metrics
    client.get("/users/u1/values")                   # 401 without a token: still counted
    body = client.get("/metrics").get_data(as_text=True)
    assert 'coresync_http_request_duration_seconds_count{method="GET",service="api",status_class="4xx",' \
           'url_rule="/users/<user_id>/values"} 1.0' in body       # OB-03: canonical route, status class
    assert 'coresync_http_request_total{method="GET",service="api",status="401"} 1.0' in body
    assert "coresync_app_info{" in body and "/health/live" not in body


def test_security_events_are_counted_by_name(db):
    """SF-033: the alert rules read coresync_security_events_total{event}."""
    client = metrics_app().test_client()
    client.post("/auth/login", headers={"Authorization": "Basic bm9ib2R5QGV4YW1wbGUuY29tOnh4eHh4eHh4"})
    body = client.get("/metrics").get_data(as_text=True)
    assert 'coresync_security_events_total{event="login_failed"} 1.0' in body
    assert "nobody" not in body


def test_token_protects_the_endpoint(db):
    client = metrics_app(metrics_token="m" * 20).test_client()
    assert client.get("/metrics").status_code == 401
    assert client.get("/metrics", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/metrics", headers={"Authorization": f"Bearer {'m' * 20}"}).status_code == 200


def test_events_service_reports_open_streams(db):
    body = metrics_app("events").test_client().get("/metrics").get_data(as_text=True)
    assert "coresync_sse_open_streams 0.0" in body
    assert 'service="events"' in body


def test_production_requires_a_metrics_token():
    prod = {"SECRET_KEY": "x" * 40, "DEV_MODE": "false", "CORS_ORIGINS": "https://app.example", "METRICS_ENABLED": "true"}
    with pytest.raises(ConfigError, match="METRICS_TOKEN"):
        load_config(prod)
    assert load_config({**prod, "METRICS_TOKEN": "t" * 16})["metrics_enabled"] is True


def test_worker_adds_dramatiq_prometheus_middleware_only_when_enabled():
    assert metrics_enabled({"METRICS_ENABLED": "true"}) and not metrics_enabled({})
    names = lambda broker: {type(m).__name__ for m in broker.middleware}   # noqa: E731
    assert "Prometheus" in names(build_broker("redis://localhost:6399/0", metrics=True))
    assert "Prometheus" not in names(build_broker("redis://localhost:6399/0"))


def test_gunicorn_hooks_prepare_and_clean_the_multiprocess_dir(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("gconf", Path(__file__).parent.parent / "src" / "gunicorn.conf.py")
    gconf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gconf)
    target = tmp_path / "prom"
    target.mkdir()
    (target / "stale.db").write_text("old")
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(target))
    gconf.on_starting(None)
    assert target.is_dir() and not any(target.iterdir())
    calls = []
    from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics
    monkeypatch.setattr(GunicornInternalPrometheusMetrics, "mark_process_dead_on_child_exit", calls.append)
    gconf.child_exit(None, type("W", (), {"pid": 42})())
    assert calls == [42]
    monkeypatch.delenv("PROMETHEUS_MULTIPROC_DIR")
    gconf.on_starting(None)
    gconf.child_exit(None, type("W", (), {"pid": 43})())
    assert calls == [42]
