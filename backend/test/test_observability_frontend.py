"""Frontend error and CSP metrics (OB-08): what is counted, and that nothing user-specific becomes a label."""
import json

import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app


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

def test_accepted_client_error_counts_by_source_only(client, db, registry):
    resp = client.post("/api/v1/client-errors", json={"type": "TypeError", "message": "secret@example.com broke",
                                                      "stack": "", "route": "/goals/abc?token=1"})
    assert resp.status_code == 202
    assert value(registry, "coresync_frontend_errors_total", source="frontend") == 1
    assert value(registry, "coresync_frontend_errors_dropped_total", reason="invalid") == 0


def test_refused_client_errors_count_as_dropped_not_accepted(client, db, registry):
    assert client.post("/api/v1/client-errors", json={"type": "T", "message": "x" * 3000}).status_code == 400
    assert client.post("/api/v1/client-errors", json={"type": ["not", "a", "string"]}).status_code == 400
    assert value(registry, "coresync_frontend_errors_dropped_total", reason="oversize") == 1
    assert value(registry, "coresync_frontend_errors_dropped_total", reason="invalid") == 1
    assert value(registry, "coresync_frontend_errors_total", source="frontend") == 0


def test_rate_limited_client_errors_are_counted(db, registry):
    app = create_app({"TESTING": True, "RATELIMIT_ENABLED": True})
    client = app.test_client()
    statuses = [client.post("/api/v1/client-errors", json={"type": "E", "message": "m"}).status_code
                for _ in range(32)]
    assert 429 in statuses
    assert value(registry, "coresync_frontend_errors_dropped_total", reason="rate_limited") == statuses.count(429)


def test_csp_reports_count_the_directive_only(client, db, registry):
    report = {"csp-report": {"document-uri": "https://app.example.com/secret/path?token=1",
                             "violated-directive": "script-src-elem", "effective-directive": "script-src-elem",
                             "blocked-uri": "https://evil.example.net/x.js"}}
    resp = client.post("/api/v1/csp-reports", data=json.dumps(report), content_type="application/csp-report")
    assert resp.status_code == 204
    assert value(registry, "coresync_csp_reports_total", directive="script-src-elem") == 1
    body = "\n".join(line for line in __import__("prometheus_client").generate_latest(registry).decode().splitlines()
                     if "csp" in line)
    assert "evil.example.net" not in body and "secret" not in body
