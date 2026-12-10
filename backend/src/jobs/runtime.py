"""Dramatiq broker setup (plans/11 I-12.08).

Imported before any actor is defined. With `REDIS_URL` set the Redis broker is
used (worker: `dramatiq jobs.registry`); without it a StubBroker keeps imports
working in tests and in `python main.py` (messages are then only processed by
a test Worker).
"""
import logging
import os
import threading
import time

import dramatiq
from dramatiq.brokers.stub import StubBroker
from dramatiq.middleware import Middleware

from config import DEFAULT_ENV_FILE, load_env_file

log = logging.getLogger("jobs")

_app = None
# Per-worker-thread state; never put it in message.options (they are serialised on retry).
_local = threading.local()


def set_app(app):
    """Use this Flask app for job contexts (tests, or a worker that built its own)."""
    global _app
    _app = app


def get_app():
    global _app
    if _app is None:
        from app_factory import create_app
        _app = create_app()
    return _app


class AppContextMiddleware(Middleware):
    """Every job runs inside a Flask app context, so `get_db()` & co. work unchanged."""

    def before_process_message(self, broker, message):
        ctx = get_app().app_context()
        ctx.push()
        _local.app_ctx = ctx

    def _pop(self, message):
        ctx = getattr(_local, "app_ctx", None)
        if ctx is not None:
            _local.app_ctx = None
            ctx.pop()

    def after_process_message(self, broker, message, *, result=None, exception=None):
        self._pop(message)

    def after_skip_message(self, broker, message):
        self._pop(message)


class JobLogMiddleware(Middleware):
    """One structured log line per job run: name, message id, correlation id, duration, outcome."""

    def before_process_message(self, broker, message):
        _local.started = time.monotonic()

    def after_process_message(self, broker, message, *, result=None, exception=None):
        started = getattr(_local, "started", None)
        duration_ms = int((time.monotonic() - started) * 1000) if started else None
        log.log(logging.ERROR if exception else logging.INFO,
                "job=%s message_id=%s correlation_id=%s retries=%s duration_ms=%s outcome=%s",
                message.actor_name, message.message_id, message.options.get("correlation_id"),
                message.options.get("retries", 0), duration_ms, "error" if exception else "ok")


class ErrorTrackingMiddleware(Middleware):
    """Failed job runs are recorded in `error_events` (source "worker", I-12.12)."""

    def after_process_message(self, broker, message, *, result=None, exception=None):
        if exception is None:
            return
        from util.error_tracking import capture_exception
        capture_exception(exception, source="worker", context={
            "job": message.actor_name, "request_id": message.options.get("correlation_id")})


def metrics_enabled(environ=os.environ):
    return str(environ.get("METRICS_ENABLED", "")).strip().lower() in ("1", "true", "yes", "on")


def build_broker(redis_url=None, metrics=False):
    if redis_url:
        from dramatiq.brokers.redis import RedisBroker
        broker = RedisBroker(url=redis_url, namespace="coresync")
        if metrics:
            # I-12.13: dramatiq_messages_total, dramatiq_message_errors_total, dramatiq_message_duration_milliseconds,
            # dramatiq_messages_inprogress … served by the worker on :9191 (dramatiq_prom_port); internal only.
            from dramatiq.middleware.prometheus import Prometheus
            broker.add_middleware(Prometheus())
    else:
        broker = StubBroker()
        broker.emit_after("process_boot")
    broker.add_middleware(AppContextMiddleware())
    broker.add_middleware(JobLogMiddleware())
    broker.add_middleware(ErrorTrackingMiddleware())   # after AppContext: its app context is still pushed
    from jobs.observability import JobMetricsMiddleware    # OB-04: last success of the periodic jobs, queue depth
    broker.add_middleware(JobMetricsMiddleware())
    return broker


load_env_file(os.environ.get("CORESYNC_ENV_FILE", DEFAULT_ENV_FILE))
broker = build_broker(os.environ.get("REDIS_URL") or None, metrics=metrics_enabled())
dramatiq.set_broker(broker)
