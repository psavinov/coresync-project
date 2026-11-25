"""Shared Redis connection (plans/11 I-12.05).

`get_redis(app)` returns one client per app, created lazily from `REDIS_URL`,
or None when Redis isn't configured (plain `python main.py` keeps working).
Tests inject a fakeredis client with `set_redis`.
"""
from flask import current_app

EXTENSION_KEY = "coresync_redis"
_UNSET = object()


def get_redis(app=None):
    app = app or current_app._get_current_object()
    client = app.extensions.get(EXTENSION_KEY, _UNSET)
    if client is _UNSET:
        url = app.config.get("redis_url")
        if url:
            import redis
            client = redis.Redis.from_url(url, socket_timeout=2, socket_connect_timeout=2,
                                          health_check_interval=30)
        else:
            client = None
        app.extensions[EXTENSION_KEY] = client
    return client


def set_redis(app, client):
    """Inject a client (tests, scripts); None disables Redis."""
    app.extensions[EXTENSION_KEY] = client
