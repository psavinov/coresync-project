"""Pub/sub for live notifications (I-08.07, plans/08 §8.3): Redis when `REDIS_URL` is set, else in-process.

    bus = get_pubsub()                      # one per app
    bus.publish("user:u1", {"type": "notification.created", ...})
    sub = bus.subscribe("user:*")           # glob pattern, like Redis PSUBSCRIBE
    msg = sub.get(timeout=1.0)              # {"channel": "user:u1", "data": {...}} or None
    sub.close()

Messages are JSON values. The in-process backend only reaches subscribers in the same process, which is enough
for `python main.py`; production runs the events process against Redis so every API process reaches every stream.
"""
import fnmatch
import json
import queue
import threading
import time

from flask import current_app

from util.redis_client import get_redis

EXTENSION_KEY = "coresync_pubsub"


class InProcessSubscription:
    def __init__(self, bus, pattern):
        self.pattern = pattern
        self._queue = queue.Queue()
        self._bus = bus

    def _deliver(self, channel, data):
        self._queue.put({"channel": channel, "data": data})

    def get(self, timeout=0.0):
        try:
            return self._queue.get(timeout=timeout) if timeout else self._queue.get_nowait()
        except queue.Empty:
            return None

    def close(self):
        self._bus._remove(self)


class InProcessPubSub:
    backend = "memory"

    def __init__(self):
        self._subs = []
        self._lock = threading.Lock()

    def publish(self, channel, msg):
        """Number of subscriptions that received it (like Redis PUBLISH)."""
        data = json.loads(json.dumps(msg))          # same JSON round-trip as Redis: no shared mutable objects
        with self._lock:
            targets = [s for s in self._subs if fnmatch.fnmatchcase(channel, s.pattern)]
        for sub in targets:
            sub._deliver(channel, data)
        return len(targets)

    def subscribe(self, pattern):
        sub = InProcessSubscription(self, pattern)
        with self._lock:
            self._subs.append(sub)
        return sub

    def _remove(self, sub):
        with self._lock:
            if sub in self._subs:
                self._subs.remove(sub)


class RedisSubscription:
    def __init__(self, client, pattern):
        self.pattern = pattern
        self._pubsub = client.pubsub(ignore_subscribe_messages=True)
        self._pubsub.psubscribe(pattern)

    def get(self, timeout=0.0):
        deadline = time.monotonic() + timeout
        while True:
            message = self._pubsub.get_message(timeout=max(deadline - time.monotonic(), 0))
            if message and message["type"] in ("pmessage", "message"):
                channel = message["channel"]
                channel = channel.decode() if isinstance(channel, bytes) else channel
                return {"channel": channel, "data": json.loads(message["data"])}
            if time.monotonic() >= deadline:
                return None

    def close(self):
        self._pubsub.close()


class RedisPubSub:
    backend = "redis"

    def __init__(self, client):
        self._client = client

    def publish(self, channel, msg):
        return self._client.publish(channel, json.dumps(msg))

    def subscribe(self, pattern):
        return RedisSubscription(self._client, pattern)


def get_pubsub(app=None):
    app = app or current_app._get_current_object()
    bus = app.extensions.get(EXTENSION_KEY)
    if bus is None:
        client = get_redis(app)
        bus = RedisPubSub(client) if client is not None else InProcessPubSub()
        app.extensions[EXTENSION_KEY] = bus
    return bus


def set_pubsub(app, bus):
    """Inject a backend (tests); None re-resolves from the Redis config on next use."""
    app.extensions[EXTENSION_KEY] = bus
