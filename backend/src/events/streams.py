"""Per-process stream router (I-08.08, plans/08 §8.3.5).

One pub/sub subscription per process (`PSUBSCRIBE user:*`) feeds a background reader that hands each message to
the in-memory queues of that user's open streams — O(1) Redis connections per process, not per client. Under
gunicorn's gevent worker, threads and queues are cooperative (monkey-patched), so 2,000 streams fit one process.
"""
import itertools
import logging
import queue
import threading
import time

import metrics
from util.pubsub import get_pubsub

log = logging.getLogger(__name__)
CLOSE = object()          # sentinel: the stream must end (revoked, replaced by a newer stream, shutdown)
MAX_PER_USER = 5          # I-08.10: a 6th stream closes the user's oldest one
MAX_PER_IP = 50           # per process; more from one address is refused (429)


class TooManyStreams(Exception):
    pass


class Stream:
    _ids = itertools.count(1)

    def __init__(self, user_id, session_id=None, ip=None):
        self.id = next(self._ids)
        self.user_id, self.session_id, self.ip = user_id, session_id, ip
        self.opened_at = time.monotonic()
        self.queue = queue.Queue()
        self.close_reason = None

    def close(self, reason):
        if self.close_reason is None:
            self.close_reason = reason
            self.queue.put(CLOSE)


class StreamRouter:
    def __init__(self, bus):
        self.bus = bus
        self._streams = {}            # user_id -> {stream_id: Stream}
        self._per_ip = {}             # ip -> open streams (O(1) limit check; I-08.20)
        self._lock = threading.Lock()
        self._thread = None
        self._stop = threading.Event()

    # --- lifecycle --------------------------------------------------------------------------------------------
    def start(self):
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._stop.clear()
                self._subscription = self.bus.subscribe("user:*")
                self._thread = threading.Thread(target=self._read, name="sse-router", daemon=True)
                self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        self._subscription.close()
        for stream in self.all_streams():
            stream.close("shutdown")

    def _read(self):
        while not self._stop.is_set():
            try:
                message = self._subscription.get(timeout=0.5)
            except Exception:                  # Redis hiccup: back off, keep the process alive
                log.warning("pub/sub read failed", exc_info=True)
                metrics.count("redis_errors_total", component="pubsub")      # OB-05
                time.sleep(1)
                continue
            if message:
                self.dispatch(message["channel"].split(":", 1)[-1], message["data"])

    # --- streams ----------------------------------------------------------------------------------------------
    def register(self, stream, max_per_ip=None):
        """Add a stream; closes the user's oldest beyond MAX_PER_USER, refuses past max_per_ip (TooManyStreams)."""
        max_per_ip = MAX_PER_IP if max_per_ip is None else max_per_ip
        with self._lock:
            if stream.ip and self._per_ip.get(stream.ip, 0) >= max_per_ip:
                raise TooManyStreams(stream.ip)
            mine = self._streams.setdefault(stream.user_id, {})
            mine[stream.id] = stream
            if stream.ip:
                self._per_ip[stream.ip] = self._per_ip.get(stream.ip, 0) + 1
            oldest = sorted(mine.values(), key=lambda s: (s.opened_at, s.id))[:max(0, len(mine) - MAX_PER_USER)]
        for old in oldest:
            old.close("replaced")
        return stream

    def unregister(self, stream):
        with self._lock:
            streams = self._streams.get(stream.user_id, {})
            if streams.pop(stream.id, None) is not None and stream.ip:
                left = self._per_ip.get(stream.ip, 1) - 1
                if left > 0:
                    self._per_ip[stream.ip] = left
                else:
                    self._per_ip.pop(stream.ip, None)
            if not streams:
                self._streams.pop(stream.user_id, None)

    def streams_of(self, user_id):
        with self._lock:
            return list(self._streams.get(user_id, {}).values())

    def all_streams(self):
        with self._lock:
            return [s for streams in self._streams.values() for s in streams.values()]

    def dispatch(self, user_id, message):
        """Route one pub/sub message to the user's streams (control events may close some)."""
        event = message.get("event")
        for stream in self.streams_of(user_id):
            if event == "session.revoked":
                data = message.get("data") or {}
                if data.get("all") or data.get("session_id") == stream.session_id:
                    stream.queue.put(message)
                    stream.close("revoked")
                continue
            stream.queue.put(message)


_router = None
_router_lock = threading.Lock()


def get_router(app=None):
    """The process-wide router, started on first use."""
    global _router
    with _router_lock:
        if _router is None:
            _router = StreamRouter(get_pubsub(app)).start()
        return _router


def reset_router():
    """Tests: stop and forget the router (e.g. after swapping the pub/sub backend)."""
    global _router
    with _router_lock:
        if _router is not None:
            _router.stop()
        _router = None
