"""Prometheus metrics (plans/11 I-12.13, plan 12 §12.6).

Off unless METRICS_ENABLED=true. Then `GET /metrics` serves, in the Prometheus text format:

* API (`service="api"`): RED metrics per endpoint from prometheus-flask-exporter —
  `coresync_http_request_duration_seconds` (histogram, labels method/status/url_rule) and
  `coresync_http_request_total`, plus `coresync_app_info`. Under gunicorn with several workers set
  PROMETHEUS_MULTIPROC_DIR (gunicorn.conf.py prepares the directory and cleans up after dead workers).
* Events service (`service="events"`): the same, minus the long-lived stream itself, plus
  `coresync_sse_open_streams` and the SSE counters/latency of `events/metrics.py` (I-08.20).
* `coresync_security_events_total{event}` (SF-033): one count per `coresync.security` log event (util/logging_setup.py).
* Worker: dramatiq's own Prometheus middleware on :9191 (`jobs/runtime.py`), not this module.

Outside DEV_MODE the endpoint needs `Authorization: Bearer <METRICS_TOKEN>` (config refuses to start
without one); production also keeps /metrics off the public proxy.
"""
import functools
import hmac
import os

from flask import current_app, request

EXCLUDED = ["/metrics", "/health", "/ping", "/events/stream"]


def _require_token(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        token = current_app.config.get("metrics_token")
        if token:
            given = request.headers.get("Authorization", "")
            if not hmac.compare_digest(given.encode(), f"Bearer {token}".encode()):
                return "Unauthorized\n", 401, {"WWW-Authenticate": "Bearer", "Content-Type": "text/plain"}
        return view(*args, **kwargs)
    return wrapped


def init_metrics(app, service="api"):
    """Attach the exporter when METRICS_ENABLED; returns it (or None)."""
    if not app.config.get("metrics_enabled"):
        return None
    kwargs = dict(path="/metrics", defaults_prefix="coresync", group_by="url_rule", excluded_paths=EXCLUDED,
                  metrics_decorator=_require_token, default_labels={"service": service})
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics
        metrics = GunicornInternalPrometheusMetrics(app, **kwargs)
    else:
        from prometheus_client import CollectorRegistry
        from prometheus_flask_exporter import PrometheusMetrics
        # Own registry per app: tests and `python main.py` may create several apps in one process.
        metrics = PrometheusMetrics(app, registry=CollectorRegistry(auto_describe=True), **kwargs)
    metrics.info("coresync_app_info", "CoreSync build", version=str(app.config.get("app_version") or "dev"),
                 service=service)
    from events import metrics as sse_metrics          # the API serves /events/* too in dev mode
    app.extensions["coresync_sse_metrics"] = sse_metrics.create(metrics.registry)
    from prometheus_client import Counter           # SF-033: alert rules watch these (monitoring/alerts.yml)
    app.extensions["coresync_security_events"] = Counter(
        "coresync_security_events_total", "coresync.security log events by name (login_failed, rate_limited, …)",
        ["event"], registry=metrics.registry)
    if service == "events":
        from prometheus_client import Gauge
        from events.streams import get_router
        Gauge("coresync_sse_open_streams", "Open SSE streams in this events process",
              registry=metrics.registry).set_function(lambda: len(get_router().all_streams()))
    app.extensions["coresync_metrics"] = metrics
    return metrics
