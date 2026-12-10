"""Sliding-window rate limiting for auth endpoints (BE-25, plans/11 I-12.05).

The limiter lives in `app.extensions`, so each app (and each test app) is
isolated. With `REDIS_URL` set, hits are stored in Redis sorted sets and the
limit holds across gunicorn workers and hosts; without it, an in-memory
limiter is used (fine for a single process, e.g. `python main.py`).
If Redis is unreachable the request is allowed (fail open) and a warning is
logged, so a cache outage never locks everyone out.
"""
import hashlib
import logging
import threading
import time
import uuid
from collections import defaultdict, deque
from functools import wraps

from flask import Response, current_app, request

from util.http import error

log = logging.getLogger(__name__)

EXTENSION_KEY = "coresync_rate_limiter"
MAX_TRACKED_KEYS = 10_000


class RateLimiter:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key, limit, window):
        """Record a hit. Returns 0 if allowed, else seconds until the next slot."""
        now = self._clock()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(window - (now - hits[0])) + 1)
            hits.append(now)
            if len(self._hits) > MAX_TRACKED_KEYS:
                for stale in [k for k, q in self._hits.items() if not q]:
                    del self._hits[stale]
            return 0

    def blocked(self, key, limit, window):
        """Seconds until a slot frees up if `key` already has `limit` hits, else 0. Records nothing."""
        now = self._clock()
        with self._lock:
            hits = self._hits.get(key)
            if not hits:
                return 0
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(window - (now - hits[0])) + 1)
            return 0

    def reset(self, key):
        with self._lock:
            self._hits.pop(key, None)


def _fail_open(op, exc):
    """Redis is unreachable: the request goes through unlimited. OB-03: count it so the abuse window is visible."""
    from metrics import count
    count("rate_limiter_fail_open_total", op=op)
    count("redis_errors_total", component="rate_limit")
    log.warning("Rate limiter unavailable (%s); %s.", exc.__class__.__name__,
                "not reset" if op == "reset" else "allowing request")


class RedisRateLimiter:
    """Same interface as RateLimiter; one sorted set per key, scored by hit time."""

    PREFIX = "ratelimit:"

    def __init__(self, redis_client, clock=time.time):
        self._redis = redis_client
        self._clock = clock

    def _name(self, key):
        return self.PREFIX + ":".join(str(part) for part in key)

    def hit(self, key, limit, window):
        now = self._clock()
        name = self._name(key)
        member = f"{now:.6f}:{uuid.uuid4().hex[:8]}"
        try:
            pipe = self._redis.pipeline()
            pipe.zremrangebyscore(name, "-inf", now - window)
            pipe.zadd(name, {member: now})
            pipe.zcard(name)
            pipe.expire(name, int(window) + 1)
            _, _, count, _ = pipe.execute()
            if count <= limit:
                return 0
            # Over the limit: don't count the rejected hit, report when the oldest expires.
            pipe = self._redis.pipeline()
            pipe.zrem(name, member)
            pipe.zrange(name, 0, 0, withscores=True)
            _, oldest = pipe.execute()
        except Exception as exc:  # fail open on cache outages
            _fail_open("check", exc)
            return 0
        oldest_score = oldest[0][1] if oldest else now
        return max(1, int(window - (now - oldest_score)) + 1)

    def blocked(self, key, limit, window):
        now = self._clock()
        name = self._name(key)
        try:
            pipe = self._redis.pipeline()
            pipe.zremrangebyscore(name, "-inf", now - window)
            pipe.zcard(name)
            pipe.zrange(name, 0, 0, withscores=True)
            _, count, oldest = pipe.execute()
        except Exception as exc:  # fail open on cache outages
            _fail_open("check", exc)
            return 0
        if count < limit:
            return 0
        oldest_score = oldest[0][1] if oldest else now
        return max(1, int(window - (now - oldest_score)) + 1)

    def reset(self, key):
        try:
            self._redis.delete(self._name(key))
        except Exception as exc:
            _fail_open("reset", exc)


def init_rate_limiter(app):
    from util.redis_client import get_redis
    client = get_redis(app)
    app.extensions[EXTENSION_KEY] = RedisRateLimiter(client) if client is not None else RateLimiter()


def too_many_requests(retry_after, scope=None):
    from util.logging_setup import security_event      # SF-031: key name only, never the IP or the account
    security_event("rate_limited", level=logging.WARNING, scope=scope or request.endpoint)
    from metrics import count
    count("rate_limit_hits_total", limiter=scope or "other")      # OB-03: per named limiter, never the key or the IP
    if scope == "client_errors":
        count("frontend_errors_dropped_total", reason="rate_limited")      # OB-08
    elif scope == "telemetry_vitals":
        count("web_vitals_rejected_total", reason="rate_limited")          # OB-22
    body, status = error(429, "Too many requests, please try again later.", code="RATE_LIMITED")
    return Response(body, status, content_type="application/json; charset=utf-8",
                    headers={"Retry-After": str(retry_after)})


def _active_limiter():
    limiter = current_app.extensions.get(EXTENSION_KEY)
    if limiter is not None and current_app.config.get("RATELIMIT_ENABLED", True):
        return limiter
    return None


def hit(key, limit, per_seconds):
    """Count one hit for an arbitrary key (e.g. `("admin", user_id)`). Returns 0 if allowed, else Retry-After."""
    limiter = _active_limiter()
    return limiter.hit(key, limit, per_seconds) if limiter is not None else 0


class FailureThrottle:
    """Counts failures per subject (e.g. one account), whatever the client IP (B-019).

    `check()` before doing the work, `failed()` when it fails, `succeeded()` to clear.
    The subject is hashed so raw emails never end up in Redis keys."""

    def __init__(self, scope, limit, per_seconds):
        self.scope, self.limit, self.per_seconds = scope, limit, per_seconds

    def _key(self, subject):
        return (self.scope, hashlib.sha256(subject.encode("utf-8")).hexdigest())

    def check(self, subject):
        limiter = _active_limiter()
        return limiter.blocked(self._key(subject), self.limit, self.per_seconds) if limiter else 0

    def failed(self, subject):
        limiter = _active_limiter()
        if limiter:
            limiter.hit(self._key(subject), self.limit, self.per_seconds)

    def succeeded(self, subject):
        limiter = _active_limiter()
        if limiter:
            limiter.reset(self._key(subject))


def rate_limit(limit, per_seconds, scope):
    """Allow `limit` requests per `per_seconds` per client IP for this endpoint."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            limiter = _active_limiter()
            if limiter is not None:
                retry_after = limiter.hit((scope, request.remote_addr), limit, per_seconds)
                if retry_after:
                    return too_many_requests(retry_after, scope)
            return f(*args, **kwargs)
        return wrapped
    return decorator
