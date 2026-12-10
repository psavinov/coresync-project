"""Mongo and Redis metrics (OB-05): what is counted, and that nothing user-specific becomes a label."""
from types import SimpleNamespace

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

def command_event(name, collection, request_id=1, micros=5000, failure=None):
    base = dict(command_name=name, request_id=request_id, duration_micros=micros, failure=failure,
                command={name: collection})
    return SimpleNamespace(**base)


def test_mongo_command_listener_times_counts_and_never_reads_the_query(registry):
    from db.observability import CommandListener
    listener = CommandListener()
    listener.started(command_event("find", "users", 1))
    listener.succeeded(command_event("find", "users", 1, micros=250_000))        # slow
    listener.started(command_event("find", "users", 2))
    listener.succeeded(command_event("find", "users", 2, micros=1_000))
    listener.started(command_event("insert", "someone_elses", 3))
    listener.succeeded(command_event("insert", "someone_elses", 3, micros=200_000))
    listener.succeeded(command_event("hello", None, 4))                         # connection chatter: ignored
    assert value(registry, "coresync_mongo_command_duration_seconds_count", command="find") == 2
    assert value(registry, "coresync_mongo_slow_commands_total", collection="users") == 1
    assert value(registry, "coresync_mongo_slow_commands_total", collection="other") == 1      # unknown name
    assert registry.get_sample_value("coresync_mongo_command_duration_seconds_count", {"command": "hello"}) is None
    assert listener._collections == {}                                           # nothing leaks between commands


def test_mongo_errors_are_classified(registry):
    from db.observability import CommandListener, code_class
    listener = CommandListener()
    for request_id, code in enumerate((11000, 50, 10107, 8000), 1):
        listener.started(command_event("update", "users", request_id))
        listener.failed(command_event("update", "users", request_id, failure={"code": code, "errmsg": "secret"}))
    for cls in ("duplicate_key", "timeout", "not_primary", "other"):
        assert value(registry, "coresync_mongo_command_errors_total", command="update", code_class=cls) == 1
    assert code_class(None) == "other"


def test_mongo_pool_listener_tracks_wait_failures_and_checked_out(registry):
    from pymongo import monitoring
    from db.observability import PoolListener
    listener = PoolListener()
    listener.connection_checked_out(SimpleNamespace(duration=0.02))
    listener.connection_checked_out(SimpleNamespace(duration=0.5))
    listener.connection_checked_in(SimpleNamespace())
    listener.connection_check_out_failed(SimpleNamespace(reason=monitoring.ConnectionCheckOutFailedReason.TIMEOUT,
                                                         duration=5.0))
    listener.connection_check_out_failed(SimpleNamespace(reason=monitoring.ConnectionCheckOutFailedReason.CONN_ERROR,
                                                         duration=None))
    assert value(registry, "coresync_mongo_pool_checked_out") == 1
    assert value(registry, "coresync_mongo_pool_checkout_wait_seconds_count") == 3
    assert value(registry, "coresync_mongo_pool_checkout_failures_total", reason="timeout") == 1
    assert value(registry, "coresync_mongo_pool_checkout_failures_total", reason="connection_error") == 1


def test_listeners_are_attached_only_when_metrics_are_on(monkeypatch):
    import pymongo
    from db import connection
    seen = []

    class Client:
        def __init__(self, *args, **kwargs):
            seen.append(kwargs)

        def get_database(self, name):
            import mongomock
            return mongomock.MongoClient()[name]

    monkeypatch.setattr(connection, "MongoClient", Client)
    monkeypatch.setattr(connection, "prepare_database", lambda app, db: None)
    for enabled in (False, True):
        app = create_app({"TESTING": True, "metrics_enabled": enabled, "mongo_uri": "mongodb://x", "database_name": "t"})
        connection.get_db(app)
    assert "event_listeners" not in seen[0] and len(seen[1]["event_listeners"]) == 2
    assert all(isinstance(listener, pymongo.monitoring._EventListener) for listener in seen[1]["event_listeners"])


def test_pubsub_publish_failure_counts_a_redis_error(db, registry):
    from notifications import service
    from util.pubsub import set_pubsub

    class Broken:
        def publish(self, *args):
            raise ConnectionError("down")

    from conftest import APP
    set_pubsub(APP, Broken())
    with APP.app_context():
        assert service._publish("u1", {"event": "notification.created"}) is False
    assert value(registry, "coresync_redis_errors_total", component="pubsub") == 1


