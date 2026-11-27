"""SSE metrics (I-08.20, plans/08 §8.7). No-ops unless METRICS_ENABLED (util/metrics.py creates them).

* `coresync_sse_connections_total{outcome}`: opened · unauthorized · rejected (per-IP limit)
* `coresync_sse_reconnects_total`: streams opened with Last-Event-ID (a client resuming)
* `coresync_sse_events_sent_total{event}`: frames written, by event type (heartbeats excluded)
* `coresync_sse_delivery_latency_seconds`: publish (`published_at` stamped by notifications.service) → frame
  handed to the server for writing, i.e. Redis + router + queue wait (measured client-side by the load test too)
* `coresync_sse_streams_closed_total{reason}`: client_gone · replaced · revoked · reauth · shutdown
* `coresync_sse_open_streams` (events service): gauge read from the router
"""
import time

from flask import current_app, has_app_context

LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)


def create(registry):
    from prometheus_client import Counter, Histogram
    return {
        "connections": Counter("coresync_sse_connections_total", "SSE connection attempts by outcome", ["outcome"],
                               registry=registry),
        "reconnects": Counter("coresync_sse_reconnects_total", "SSE streams resumed with Last-Event-ID",
                              registry=registry),
        "sent": Counter("coresync_sse_events_sent_total", "SSE frames sent by event type", ["event"], registry=registry),
        "latency": Histogram("coresync_sse_delivery_latency_seconds", "Publish to SSE frame written",
                             buckets=LATENCY_BUCKETS, registry=registry),
        "closed": Counter("coresync_sse_streams_closed_total", "SSE streams ended by reason", ["reason"],
                          registry=registry),
    }


def _metrics():
    return current_app.extensions.get("coresync_sse_metrics") if has_app_context() else None


def connection(outcome, resumed=False):
    m = _metrics()
    if m:
        m["connections"].labels(outcome).inc()
        if resumed and outcome == "opened":
            m["reconnects"].inc()


def sent(event, published_at=None, now=None):
    m = _metrics()
    if not m:
        return
    m["sent"].labels(event).inc()
    if isinstance(published_at, (int, float)):
        m["latency"].observe(max(0.0, (now or time.time()) - published_at))


def closed(reason):
    m = _metrics()
    if m:
        m["closed"].labels(reason).inc()
