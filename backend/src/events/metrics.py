"""SSE metrics (I-08.20, plans/08 §8.7). No-ops unless METRICS_ENABLED; the metrics are declared in metrics/definitions.py (OB-02).

* `coresync_sse_connections_total{outcome}`: opened · unauthorized · rejected (per-IP limit)
* `coresync_sse_reconnects_total`: streams opened with Last-Event-ID (a client resuming)
* `coresync_sse_events_sent_total{event}`: frames written, by event type (heartbeats excluded)
* `coresync_sse_delivery_latency_seconds`: publish (`published_at` stamped by notifications.service) → frame
  handed to the server for writing, i.e. Redis + router + queue wait (measured client-side by the load test too)
* `coresync_sse_streams_closed_total{reason}`: client_gone · replaced · revoked · reauth · shutdown
* `coresync_sse_open_streams` (events service): gauge read from the router
"""
import time

import metrics as m


def connection(outcome, resumed=False):
    m.count("sse_connections_total", outcome=outcome)
    if resumed and outcome == "opened":
        m.count("sse_reconnects_total")


def sent(event, published_at=None, now=None):
    m.count("sse_events_sent_total", event=event)
    if isinstance(published_at, (int, float)):
        m.observe("sse_delivery_latency_seconds", max(0.0, (now or time.time()) - published_at))


def closed(reason):
    m.count("sse_streams_closed_total", reason=reason)
