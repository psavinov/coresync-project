"""Pub/sub layer (I-08.07): the same contract on the in-process and Redis (fakeredis) backends."""
import threading

import fakeredis
import flask
import pytest

from util.pubsub import InProcessPubSub, RedisPubSub, get_pubsub, set_pubsub
from util.redis_client import set_redis


@pytest.fixture(params=["memory", "redis"])
def bus(request):
    if request.param == "memory":
        return InProcessPubSub()
    return RedisPubSub(fakeredis.FakeRedis(server=fakeredis.FakeServer()))


def test_pattern_subscribers_get_matching_channels_only(bus):
    users = bus.subscribe("user:*")
    one = bus.subscribe("user:u1")
    assert bus.publish("user:u1", {"type": "notification.created", "id": "n1"}) == 2
    assert bus.publish("admin:x", {"type": "noise"}) == 0
    assert users.get(timeout=1) == {"channel": "user:u1", "data": {"type": "notification.created", "id": "n1"}}
    assert one.get(timeout=1)["data"]["id"] == "n1"
    assert users.get(timeout=0.05) is None and one.get(timeout=0.05) is None
    users.close()
    one.close()


def test_messages_arrive_in_order_and_close_stops_delivery(bus):
    sub = bus.subscribe("user:*")
    for i in range(5):
        bus.publish(f"user:u{i % 2}", {"seq": i})
    assert [sub.get(timeout=1)["data"]["seq"] for _ in range(5)] == [0, 1, 2, 3, 4]
    sub.close()
    assert bus.publish("user:u1", {"seq": 99}) == 0


def test_payloads_are_json_copies(bus):
    msg = {"items": [1, 2], "nested": {"a": "é"}}
    sub = bus.subscribe("c")
    bus.publish("c", msg)
    msg["items"].append(3)
    assert sub.get(timeout=1)["data"] == {"items": [1, 2], "nested": {"a": "é"}}
    sub.close()


def test_a_subscriber_on_another_thread_receives(bus):
    sub = bus.subscribe("user:*")
    got = []
    reader = threading.Thread(target=lambda: got.append(sub.get(timeout=2)))
    reader.start()
    bus.publish("user:u7", {"hello": True})
    reader.join(3)
    assert got and got[0]["channel"] == "user:u7"
    sub.close()


def test_backend_follows_redis_config():
    app = flask.Flask("t")
    set_redis(app, None)
    assert get_pubsub(app).backend == "memory" and get_pubsub(app) is get_pubsub(app)
    other = flask.Flask("t2")
    set_redis(other, fakeredis.FakeRedis())
    assert get_pubsub(other).backend == "redis"
    set_pubsub(other, None)
    set_redis(other, None)
    with other.app_context():
        assert get_pubsub().backend == "memory"
