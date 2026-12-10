"""Prometheus metrics (plans/11 I-12.13, plan 12 §12.6).

Off unless METRICS_ENABLED=true. Then `GET /metrics` serves, in the Prometheus text format:

* API (`service="api"`): RED metrics per endpoint — `coresync_http_request_duration_seconds` (histogram, labels
  method/status_class/url_rule, the route without the /api/v1 prefix) and `coresync_http_request_total{method,status}`,
  `coresync_http_requests_in_flight`, plus `coresync_app_info`. Everything else is declared in `metrics/definitions.py`
  and written through `metrics.count/observe/set_gauge` (OB-02). Under gunicorn with several workers set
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
import re
from timeit import default_timer

from flask import current_app, g, request

import metrics as app_metrics

EXCLUDED = ["/metrics", "/health", "/ping", "/events/stream"]
_EXCLUDED = [re.compile(p) for p in EXCLUDED]
# OB-03: 10 buckets (+Inf) instead of prometheus_client's 14 defaults; the exact status stays on the counter.
HTTP_BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)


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


def _canonical(path):
    from util.api_version import PREFIX
    return path[len(PREFIX):] if path.startswith(PREFIX + "/") else path


def _excluded(path):
    path = _canonical(path)
    return any(pattern.match(path) for pattern in _EXCLUDED)


def _route():
    """The route template without the /api/v1 prefix: the legacy alias and the versioned path are one series."""
    rule = request.url_rule.rule if request.url_rule is not None else None
    return _canonical(rule) if rule else "unmatched"


def _init_http_metrics(app, metrics, service):
    """RED metrics (OB-03; replaces prometheus-flask-exporter's defaults, same names).

    `coresync_http_request_duration_seconds{service,method,status_class,url_rule}` is the only histogram: the exact
    status moved to the counter `coresync_http_request_total{service,method,status}` (alerts read that one)."""
    from prometheus_client import Counter, Histogram
    registry = metrics.registry
    duration = Histogram("coresync_http_request_duration_seconds", "Flask HTTP request duration in seconds",
                         ("service", "method", "status_class", "url_rule"), registry=registry, buckets=HTTP_BUCKETS)
    total = Counter("coresync_http_request_total", "Total number of HTTP requests", ("service", "method", "status"),
                    registry=registry)

    @app.before_request
    def http_metrics_start():
        request.prom_start_time = default_timer()
        if not _excluded(request.path):
            g.metrics_in_flight = True
            app_metrics.add_gauge("http_requests_in_flight", 1)

    @app.after_request
    def http_metrics_finish(response):
        started = getattr(request, "prom_start_time", None)
        if started is not None and not _excluded(request.path) and not getattr(request, "prom_done", False):
            request.prom_done = True
            status = response.status_code
            duration.labels(service, request.method, f"{status // 100}xx", _route()).observe(
                max(default_timer() - started, 0))
            total.labels(service, request.method, str(status)).inc()
        return response

    @app.teardown_request
    def http_metrics_end(exc=None):
        if getattr(g, "metrics_in_flight", False):
            g.metrics_in_flight = False
            app_metrics.add_gauge("http_requests_in_flight", -1)


def init_metrics(app, service="api"):
    """Attach the exporter when METRICS_ENABLED; returns it (or None)."""
    if not app.config.get("metrics_enabled"):
        return None
    kwargs = dict(path="/metrics", defaults_prefix="coresync", group_by="url_rule", excluded_paths=EXCLUDED,
                  metrics_decorator=_require_token, default_labels={"service": service}, export_defaults=False)
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics
        metrics = GunicornInternalPrometheusMetrics(app, **kwargs)
    else:
        from prometheus_client import CollectorRegistry
        from prometheus_flask_exporter import PrometheusMetrics
        # Own registry per app: tests and `python main.py` may create several apps in one process.
        metrics = PrometheusMetrics(app, registry=CollectorRegistry(auto_describe=True), **kwargs)
    metrics.info("coresync_exporter_info", "Information about the Prometheus Flask exporter", version=metrics.version)
    metrics.info("coresync_app_info", "CoreSync build", version=str(app.config.get("app_version") or "dev"),
                 service=service)
    app_metrics.bind(metrics.registry, service=service)     # OB-02: every declared metric (metrics/definitions.py)
    _init_http_metrics(app, metrics, service)
    if service == "events":
        from prometheus_client import Gauge
        from events.streams import get_router
        Gauge("coresync_sse_open_streams", "Open SSE streams in this events process",
              registry=metrics.registry).set_function(lambda: len(get_router().all_streams()))
    app.extensions["coresync_metrics"] = metrics
    return metrics
