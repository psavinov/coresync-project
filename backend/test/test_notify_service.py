"""`notify()` service and control events (I-08.03)."""
import ast
from pathlib import Path

import pytest

from notifications import service
from util.pubsub import InProcessPubSub, set_pubsub
from helpers import unstamped


@pytest.fixture
def bus(app):
    bus = InProcessPubSub()
    set_pubsub(app, bus)
    yield bus
    set_pubsub(app, None)


def test_notify_stores_and_publishes_once_per_dedupe_key(app, db, bus):
    sub = bus.subscribe("user:*")
    with app.app_context():
        doc = service.notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Call mom"}, data={"action_id": "a1"},
                             priority="high", dedupe_key="reminder:a1:2024-05-01")
        assert service.notify("u1", "reminder.due", "REMINDER_DUE", dedupe_key="reminder:a1:2024-05-01") is None
    frame = sub.get(timeout=1)
    assert frame["channel"] == "user:u1"
    assert frame["data"]["event"] == "notification.created" and frame["data"]["id"] == doc["_id"]
    assert frame["data"]["data"] == {"id": doc["_id"], "type": "reminder.due",
                                     "i18n": {"code": "REMINDER_DUE", "params": {"summary": "Call mom"}},
                                     "data": {"action_id": "a1"}, "priority": "high",
                                     "created_at": doc["created_at"].isoformat() + "Z", "read_at": None}
    assert sub.get(timeout=0.05) is None                     # the duplicate published nothing
    assert db.notifications.count_documents({"user_id": "u1"}) == 1


def test_publishing_failure_never_fails_the_producer(app, db, monkeypatch):
    class Broken:
        def publish(self, channel, msg):
            raise ConnectionError("redis down")
    set_pubsub(app, Broken())
    try:
        with app.app_context():
            assert service.notify("u1", "system.notice", "WELCOME") is not None
            assert service.publish_control("u1", "notification.read", {"id": "x"}) is False
    finally:
        set_pubsub(app, None)


def test_control_events(app, bus, client, db, headers):
    sub = bus.subscribe("user:u1")
    with app.app_context():
        assert service.publish_control("u1", "notification.read", {"id": "n1"}) is True
        with pytest.raises(ValueError):
            service.publish_control("u1", "party")
    assert unstamped(sub.get(timeout=1)["data"]) == {"event": "notification.read", "data": {"id": "n1"}}
    db.sessions.insert_one({"_id": "s-x", "user_id": "u1"})
    client.delete("/users/u1/sessions/s-x", headers=headers)
    assert unstamped(sub.get(timeout=1)["data"]) == {"event": "session.revoked", "data": {"session_id": "s-x"}}
    from auth.sessions import revoke_all_sessions          # logout-all, password change, account deletion
    with app.app_context():
        revoke_all_sessions("u1")
    assert unstamped(sub.get(timeout=1)["data"]) == {"event": "session.revoked", "data": {"all": True}}


def test_producers_never_import_sse_code():
    """Only the events process (events/…, I-08.08+) may know about SSE; notify() needs repository + pub/sub only."""
    tree = ast.parse((Path(service.__file__)).read_text())
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert imported <= {"logging", "time", "db.connection", "notifications", "notifications.model", "util.pubsub",
                        "util.time_util"}
