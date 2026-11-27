"""Events process: per-process stream router (I-08.08)."""
import time

import pytest

from events.streams import CLOSE, Stream, StreamRouter
from util.pubsub import InProcessPubSub


@pytest.fixture
def router():
    r = StreamRouter(InProcessPubSub()).start()
    yield r
    r.stop()


def drain(stream, timeout=1.0):
    return stream.queue.get(timeout=timeout)


def test_one_subscription_routes_to_each_users_streams(router):
    a1, a2, b = (router.register(Stream(u, sid)) for u, sid in (("u1", "s1"), ("u1", "s2"), ("u2", "s3")))
    started = time.monotonic()
    router.bus.publish("user:u1", {"event": "notification.created", "id": "n1"})
    assert drain(a1)["id"] == "n1" and drain(a2)["id"] == "n1"
    assert time.monotonic() - started < 1.0                     # producer → stream well under a second
    assert b.queue.empty()
    router.unregister(a2)
    router.bus.publish("user:u1", {"event": "notification.read", "data": {"id": "n1"}})
    assert drain(a1)["event"] == "notification.read" and a2.queue.empty()
    assert len(router.all_streams()) == 2


def test_session_revoked_closes_the_matching_streams(router):
    phone, laptop = router.register(Stream("u1", "s-phone")), router.register(Stream("u1", "s-laptop"))
    router.dispatch("u1", {"event": "session.revoked", "data": {"session_id": "s-phone"}})
    assert drain(phone)["event"] == "session.revoked" and drain(phone) is CLOSE and phone.close_reason == "revoked"
    assert laptop.queue.empty()
    router.dispatch("u1", {"event": "session.revoked", "data": {"all": True}})
    assert drain(laptop)["event"] == "session.revoked" and drain(laptop) is CLOSE


def test_events_service_app_has_only_the_events_blueprint():
    from app_factory import create_app
    events_app = create_app({"TESTING": True}, service="events")
    rules = {r.rule for r in events_app.url_map.iter_rules()}
    assert "/events/health" in rules and "/users/<user_id>/values" not in rules
    from events import streams
    streams.reset_router()
    with events_app.app_context():
        assert events_app.test_client().get("/events/health").get_json()["status"] == "ok"
    streams.reset_router()


def test_sixth_stream_closes_the_oldest_and_ip_cap(router):
    from events import streams as s
    opened = [router.register(Stream("u1", f"s{i}", ip="10.0.0.1")) for i in range(5)]
    sixth = router.register(Stream("u1", "s5", ip="10.0.0.1"))
    assert opened[0].close_reason == "replaced" and drain(opened[0]) is CLOSE
    assert all(st.close_reason is None for st in opened[1:]) and sixth.close_reason is None
    original = s.MAX_PER_IP
    s.MAX_PER_IP = 6
    try:
        with pytest.raises(s.TooManyStreams):
            router.register(Stream("u2", "x", ip="10.0.0.1"))
        router.register(Stream("u2", "y", ip="10.0.0.2"))
    finally:
        s.MAX_PER_IP = original


def test_per_ip_count_follows_register_and_unregister():
    from events.streams import Stream, StreamRouter, TooManyStreams
    router = StreamRouter(bus=None)
    a, b = Stream("u1", ip="1.1.1.1"), Stream("u2", ip="1.1.1.1")
    router.register(a, max_per_ip=2)
    router.register(b, max_per_ip=2)
    with pytest.raises(TooManyStreams):
        router.register(Stream("u3", ip="1.1.1.1"), max_per_ip=2)
    router.unregister(a)
    router.unregister(a)                       # twice: no double decrement
    router.register(Stream("u3", ip="1.1.1.1"), max_per_ip=2)
    router.unregister(b)
    assert router._per_ip == {"1.1.1.1": 1}
