"""`GET /events/stream`: auth, frames, heartbeats, replay, re-auth (I-08.09)."""
import json
import time

import pytest

from conftest import auth, make_token
from events import streams
from notifications.service import notify, publish_control
from util.pubsub import InProcessPubSub, set_pubsub
from helpers import unstamped


@pytest.fixture
def live(app, user):
    streams.reset_router()
    set_pubsub(app, InProcessPubSub())
    app.config["sse_heartbeat_seconds"] = 0.2
    yield app
    streams.reset_router()
    set_pubsub(app, None)
    app.config.pop("sse_heartbeat_seconds", None)


def parse(chunk):
    if chunk.startswith(":"):
        return {"comment": chunk.strip()}
    out = {}
    for line in chunk.strip().splitlines():
        key, _, value = line.partition(": ")
        out[key] = json.loads(value) if key == "data" else value
    return out


def frames(resp):
    for chunk in resp.response:
        yield parse(chunk.decode() if isinstance(chunk, bytes) else chunk)


def next_event(it, event, limit=50):
    for f in it:
        if f.get("event") == event:
            return f
        limit -= 1
        if limit == 0:
            break
    raise AssertionError(f"no {event} frame")


def wait_for_stream(user_id="u1", timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if streams.get_router().streams_of(user_id):
            return
        time.sleep(0.01)
    raise AssertionError("stream not registered")


def test_headers_snapshot_live_frames_and_heartbeats(live, client, db):
    with live.app_context():
        notify("u1", "system.notice", "OLD", db=db)
    resp = client.get("/events/stream", headers=auth("u1"), buffered=False)
    assert resp.status_code == 200 and resp.mimetype == "text/event-stream"
    assert resp.headers["Cache-Control"] == "no-cache" and resp.headers["X-Accel-Buffering"] == "no"
    it = frames(resp)
    assert next(it) == {"event": "unread.count", "data": {"unread": 1}}
    wait_for_stream()
    started = time.monotonic()
    with live.app_context():
        doc = notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Call mom"}, db=db)
    created = next_event(it, "notification.created")
    assert time.monotonic() - started < 1.0                          # producer → stream ≤ 1 s
    assert created["id"] == doc["_id"] and created["data"]["i18n"]["code"] == "REMINDER_DUE"
    assert {"comment": ": keep-alive"} in [next(it) for _ in range(2)]
    with live.app_context():
        publish_control("u1", "notification.read", {"id": doc["_id"], "unread": 1})
    assert next_event(it, "notification.read")["data"] == {"id": doc["_id"], "unread": 1}
    resp.close()


def test_reconnect_replays_missed_events_without_duplicates(live, client, db):
    with live.app_context():
        ids = [notify("u1", "system.notice", f"N{i}", db=db)["_id"] for i in range(3)]
    resp = client.get("/events/stream", headers={**auth("u1"), "Last-Event-ID": ids[0]}, buffered=False)
    it = frames(resp)
    assert [next(it)["id"] for _ in range(2)] == ids[1:]
    wait_for_stream()
    with live.app_context():                     # a duplicate live message of a replayed one is skipped
        streams.get_router().dispatch("u1", {"event": "notification.created", "id": ids[2], "data": {}})
        new = notify("u1", "system.notice", "N3", db=db)["_id"]
    assert next_event(it, "notification.created")["id"] == new
    resp.close()
    via_query = client.get(f"/events/stream?last_event_id={ids[1]}", headers=auth("u1"), buffered=False)
    assert next(frames(via_query))["id"] == ids[2]
    via_query.close()


def test_auth_reauth_at_expiry_and_revocation(live, client, db):
    assert client.get("/events/stream").status_code == 401
    assert client.get("/events/stream", headers={"Authorization": "Bearer nope"}).status_code == 401
    short = client.get("/events/stream", headers={"Authorization": f"Bearer {make_token('u1', minutes=0.02)}"},
                       buffered=False)
    assert next_event(frames(short), "session.reauth", limit=20)["data"] == {}
    short.close()
    resp = client.get("/events/stream", headers=auth("u1"), buffered=False)
    it = frames(resp)
    next(it)
    wait_for_stream()
    with live.app_context():
        publish_control("u1", "session.revoked", {"all": True})
    assert next_event(it, "session.revoked")["data"] == {"all": True}
    assert list(it) == []                                            # the stream ended
    assert streams.get_router().streams_of("u1") == []


def test_replaced_stream_is_told_why_and_logout_closes_its_session_stream(live, client, db):
    from events import streams as s
    resp = client.get("/events/stream", headers=auth("u1"), buffered=False)
    it = frames(resp)
    next(it)
    wait_for_stream()
    [stream] = s.get_router().streams_of("u1")
    stream.close("replaced")
    assert next_event(it, "stream.closed")["data"] == {"reason": "replaced"}
    assert list(it) == []
    # logout of one session publishes session.revoked for it
    sub = live.extensions["coresync_pubsub"].subscribe("user:u1")
    db.sessions.insert_one({"_id": "sess-1", "user_id": "u1", "token_hash": "x"})
    from auth import sessions
    with live.test_request_context(headers={"Cookie": "x"}):
        from unittest import mock
        with mock.patch.object(sessions, "_parse_cookie", return_value=("sess-1", None)):
            sessions.revoke_current_session()
    assert unstamped(sub.get(timeout=1)["data"]) == {"event": "session.revoked", "data": {"session_id": "sess-1"}}


def test_too_many_streams_from_one_address_is_429(live, client, monkeypatch):
    from events import streams as s
    monkeypatch.setattr(s, "MAX_PER_IP", 0)
    assert client.get("/events/stream", headers=auth("u1")).status_code == 429


def test_sse_metrics_count_connections_frames_latency_and_close_reason(live, client, db):
    """I-08.20: connections by outcome, reconnects, frames by event, publish → frame latency, close reasons."""
    from prometheus_client import CollectorRegistry
    from events import metrics as sse_metrics
    registry = CollectorRegistry()
    live.extensions["coresync_sse_metrics"] = sse_metrics.create(registry)
    value = lambda name, **labels: registry.get_sample_value(name, labels) or 0   # noqa: E731
    try:
        assert client.get("/events/stream").status_code == 401
        resp = client.get("/events/stream", headers=auth("u1"), buffered=False)
        it = frames(resp)
        next_event(it, "unread.count")
        wait_for_stream()
        with live.app_context():
            notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Run"}, db=db)
        next_event(it, "notification.created")
        resp.close()
        resumed = client.get("/events/stream", headers={**auth("u1"), "Last-Event-ID": "0"}, buffered=False)
        next(frames(resumed), None)
        resumed.close()

        assert value("coresync_sse_connections_total", outcome="unauthorized") == 1
        assert value("coresync_sse_connections_total", outcome="opened") == 2
        assert value("coresync_sse_reconnects_total") == 1
        assert value("coresync_sse_events_sent_total", event="unread.count") == 1
        assert value("coresync_sse_events_sent_total", event="notification.created") >= 2   # live + replay
        assert value("coresync_sse_delivery_latency_seconds_count") == 1                   # live frames only
        assert 0 <= value("coresync_sse_delivery_latency_seconds_sum") < 1
        assert value("coresync_sse_streams_closed_total", reason="client_gone") == 2
    finally:
        live.extensions.pop("coresync_sse_metrics", None)


def test_per_ip_limit_comes_from_config(live, client, db, monkeypatch):
    monkeypatch.setitem(live.config, "sse_max_streams_per_ip", "1")
    first = client.get("/events/stream", headers=auth("u1"), buffered=False)
    next(frames(first))
    wait_for_stream()
    assert client.get("/events/stream", headers=auth("u1")).status_code == 429
    first.close()
