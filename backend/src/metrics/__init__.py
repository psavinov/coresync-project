"""Metric helper (OB-02): one place to count, observe and set application metrics.

    from metrics import count, observe, set_gauge
    count("email_total", category="digest", outcome="sent")     # unknown label values are counted as "other"
    observe("ai_provider_duration_seconds", 0.8, provider="rules")

* Every metric is declared in `metrics/definitions.py` (name, labels with closed value lists). A label value that
  isn't in its list becomes `other`, so a caller can never add a series by passing user input.
* Calls are no-ops until `bind()` ran: `util/metrics.py` binds the API/events registry when METRICS_ENABLED; in the
  worker and scheduler the first call binds lazily (the worker must not import prometheus_client before dramatiq's
  boot has set the multiprocess directory).
* A `service` label that a metric declares is filled in automatically from `bind(service=…)`.
* Misuse (unknown metric or label name) raises under tests (METRICS_STRICT=true) and is logged once otherwise: a
  metrics typo must never break a request.
"""
import logging
import os
import threading

from metrics.definitions import BY_NAME, COUNTER, DEFINITIONS, GAUGE, HISTOGRAM, SERVICES  # noqa: F401

log = logging.getLogger(__name__)
PREFIX = "coresync_"
OTHER = "other"

_lock = threading.RLock()
_state = {"objects": None, "registry": None, "service": "api"}
_warned = set()


def enabled_by_env(environ=os.environ):
    return str(environ.get("METRICS_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def _strict():
    return str(os.environ.get("METRICS_STRICT", "")).strip().lower() in ("1", "true", "yes", "on")


def bind(registry=None, service="api"):
    """Create every declared metric on `registry` (a fresh one when None). Returns the registry."""
    from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram
    registry = registry if registry is not None else CollectorRegistry()
    objects = {}
    for metric in DEFINITIONS:
        if metric.scope != "app":           # OB-12: the business exporter serves its own metrics
            continue
        labels = tuple(metric.labels)
        if metric.kind == COUNTER:
            obj = Counter(metric.name, metric.help, labels, registry=registry)
        elif metric.kind == GAUGE:
            obj = Gauge(metric.name, metric.help, labels, registry=registry, multiprocess_mode=metric.mode)
        else:
            obj = Histogram(metric.name, metric.help, labels, registry=registry, buckets=metric.buckets)
        objects[metric.name] = obj
    with _lock:
        _state.update(objects=objects, registry=registry, service=service)
    return registry


def unbind():
    """Forget the bound metrics (tests)."""
    with _lock:
        _state.update(objects=None, registry=None, service="api")


def registry():
    return _state["registry"]


def serve(port, host="0.0.0.0"):
    """Expose the bound registry over HTTP (processes without Flask: the scheduler)."""
    from prometheus_client import start_http_server
    if _state["objects"] is None:
        bind(service="scheduler")
    return start_http_server(port, addr=host, registry=_state["registry"])


def _objects():
    objects = _state["objects"]
    if objects is None and enabled_by_env():
        with _lock:
            if _state["objects"] is None:
                bind(service=os.environ.get("METRICS_SERVICE", "worker"))
            objects = _state["objects"]
    return objects


def _fail(message):
    if _strict():
        raise ValueError(message)
    if message not in _warned:
        _warned.add(message)
        log.warning("metrics: %s", message)


def _resolve(name, labels):
    """(metric object, label values in declaration order) or None when metrics are off or the call is invalid."""
    objects = _objects()
    if objects is None:
        return None
    full = name if name.startswith(PREFIX) else PREFIX + name
    definition = BY_NAME.get(full)
    if definition is None or definition.scope != "app":
        _fail(f"unknown metric {full}")
        return None
    labels = dict(labels)
    if "service" in definition.labels and "service" not in labels:
        labels["service"] = _state["service"]
    if set(labels) != set(definition.labels):
        _fail(f"{full}: labels {sorted(labels)} != declared {sorted(definition.labels)}")
        return None
    values = []
    for label, allowed in definition.labels.items():
        value = str(labels[label])
        values.append(value if value in allowed else OTHER)
    return objects[full], values


def count(name, n=1, **labels):
    found = _resolve(name, labels)
    if found:
        obj, values = found
        (obj.labels(*values) if values else obj).inc(n)


def observe(name, value, **labels):
    found = _resolve(name, labels)
    if found:
        obj, values = found
        (obj.labels(*values) if values else obj).observe(value)


def set_gauge(name, value, **labels):
    found = _resolve(name, labels)
    if found:
        obj, values = found
        (obj.labels(*values) if values else obj).set(value)


def add_gauge(name, delta, **labels):
    found = _resolve(name, labels)
    if found:
        obj, values = found
        (obj.labels(*values) if values else obj).inc(delta)
