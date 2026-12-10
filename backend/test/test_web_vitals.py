"""Web vitals beacon (OB-22): what is observed, what is refused and counted, and that nothing user-specific is kept."""
import json
import logging

import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app
from controller.telemetry_controller import MAX_BODY

URL = "/api/v1/telemetry/vitals"
SECONDS = "coresync_web_vitals_seconds"


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def beacon(client, body, content_type="application/json"):
    data = body if isinstance(body, (str, bytes)) else json.dumps(body)
    return client.post(URL, data=data, content_type=content_type)


def rejected(registry, reason):
    return value(registry, "coresync_web_vitals_rejected_total", reason=reason)


def series(registry, prefix):
    return [s for m in registry.collect() for s in m.samples if s.name.startswith(prefix)]


def test_beacon_observes_each_metric_in_base_units(client, registry):
    resp = beacon(client, {"route_group": "today", "metrics": {"LCP": 1800, "INP": 120, "TTFB": 300, "CLS": 0.07}})
    assert resp.status_code == 204 and resp.data == b""
    assert value(registry, f"{SECONDS}_count", metric="LCP", route_group="today") == 1
    assert value(registry, f"{SECONDS}_sum", metric="LCP", route_group="today") == pytest.approx(1.8)
    assert value(registry, f"{SECONDS}_bucket", metric="INP", route_group="today", le="0.2") == 1
    assert value(registry, f"{SECONDS}_sum", metric="TTFB", route_group="today") == pytest.approx(0.3)
    assert value(registry, "coresync_web_vitals_cls_sum", route_group="today") == pytest.approx(0.07)
    assert value(registry, "coresync_web_vitals_cls_bucket", route_group="today", le="0.1") == 1


def test_partial_beacon_and_clamped_values(client, registry):
    assert beacon(client, {"route_group": "report", "metrics": {"LCP": 9e9, "CLS": -3}}).status_code == 204
    assert value(registry, f"{SECONDS}_sum", metric="LCP", route_group="report") == pytest.approx(60.0)
    assert value(registry, "coresync_web_vitals_cls_sum", route_group="report") == 0
    assert value(registry, f"{SECONDS}_count", metric="INP", route_group="report") == 0


@pytest.mark.parametrize("body", [
    {"route_group": "/app/goals/6650f0c1?token=x", "metrics": {"LCP": 1}},          # unknown group (a path)
    {"route_group": "today", "metrics": {"FID": 1}},                                # unknown metric
    {"route_group": "today", "metrics": {"LCP": 1, "user": "a@b.c"}},               # extra metric key
    {"route_group": "today", "metrics": {"LCP": 1}, "user_id": "u1"},               # extra top-level key
    {"route_group": "today", "metrics": {}},                                        # nothing to observe
    {"route_group": "today", "metrics": {"LCP": "1800"}},                           # not a number
    {"route_group": "today", "metrics": {"LCP": True}},                             # bool is not a number
    {"route_group": "today", "metrics": [["LCP", 1]]},
    ["today"],
    '{"route_group": "today", "metrics": {"LCP": NaN}}',
    '{"route_group": "today", "metrics": {"LCP": Infinity}}',
    "not json",
    b"\xff\xfe",
])
def test_invalid_beacons_are_refused_counted_and_add_no_series(client, registry, body):
    resp = beacon(client, body)
    assert resp.status_code == 400
    assert rejected(registry, "schema") == 1
    assert series(registry, SECONDS) == [] or all(s.value == 0 for s in series(registry, SECONDS))
    assert not any(s.labels.get("route_group") not in (None, "today") for s in series(registry, "coresync_web_vitals"))


def test_non_json_content_type_is_refused(client, registry):
    # text/plain would be a CORS "simple request" any site could send; JSON forces the preflight.
    resp = beacon(client, {"route_group": "today", "metrics": {"LCP": 1}}, content_type="text/plain")
    assert resp.status_code == 400
    assert rejected(registry, "schema") == 1
    assert value(registry, f"{SECONDS}_count", metric="LCP", route_group="today") == 0


def test_oversize_body_is_refused(client, registry):
    body = json.dumps({"route_group": "today", "metrics": {"LCP": 1}}) + " " * MAX_BODY
    assert beacon(client, body).status_code == 400
    assert rejected(registry, "size") == 1
    assert value(registry, f"{SECONDS}_count", metric="LCP", route_group="today") == 0


def test_flood_from_one_ip_is_rate_limited_and_counted(db, registry):
    app = create_app({"TESTING": True, "RATELIMIT_ENABLED": True})
    client = app.test_client()
    body = {"route_group": "map", "metrics": {"TTFB": 200}}
    statuses = [beacon(client, body).status_code for _ in range(35)]
    assert statuses.count(204) == 30 and statuses.count(429) == 5
    assert rejected(registry, "rate_limited") == 5
    assert value(registry, "coresync_rate_limit_hits_total", limiter="telemetry_vitals") == 5
    assert value(registry, f"{SECONDS}_count", metric="TTFB", route_group="map") == 30


def test_no_cookie_set_nothing_stored_nothing_identifying_logged(client, db, registry, caplog):
    client.set_cookie("refresh_token", "secret-cookie-value")
    caplog.set_level(logging.DEBUG)
    before = {name: db[name].count_documents({}) for name in db.list_collection_names()}
    resp = client.post(URL, data=json.dumps({"route_group": "settings", "metrics": {"INP": 80}}),
                       content_type="application/json", headers={"Authorization": "Bearer abc.def.ghi"},
                       environ_base={"REMOTE_ADDR": "203.0.113.77"})
    assert resp.status_code == 204
    assert "Set-Cookie" not in resp.headers
    assert {name: db[name].count_documents({}) for name in db.list_collection_names()} == before
    text = caplog.text
    for secret in ("203.0.113.77", "secret-cookie-value", "abc.def.ghi"):
        assert secret not in text
