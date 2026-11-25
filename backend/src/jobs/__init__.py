"""Background jobs (plans/11 I-12.08). Conventions:

* Define jobs with `@job(...)` in a module under `jobs/` and import it in `jobs/registry.py`.
* Every job is **idempotent**. Pass `idempotency_key=` (a natural id such as
  "weekly-report:<user>:<week>") to `enqueue()`; a key that already completed is skipped.
* Each job has a time limit and retries with exponential backoff (1 s → 5 min); after
  `max_retries` the message goes to the dead-letter queue (`<queue>.XQ` in Redis).
* Every run logs one line with the correlation id and duration (`JobLogMiddleware`).
* Periodic jobs are declared in `jobs/scheduler.py`; a Redis lock makes sure only one
  scheduler instance enqueues each tick.

Run locally:  cd backend/src && dramatiq jobs.registry   (needs REDIS_URL)
              python -m jobs.scheduler
"""
import datetime
import functools
import logging
import uuid

import dramatiq

from jobs.runtime import broker  # noqa: F401  (must be configured before actors are defined)

log = logging.getLogger("jobs")

JOB_RUNS = "job_runs"


def _db():
    from db.connection import get_db
    return get_db()


def job(*, queue="default", max_retries=5, time_limit_seconds=300, min_backoff_ms=1000,
        max_backoff_ms=300_000):
    """Register a function as a Dramatiq actor with CoreSync conventions."""
    def decorator(fn):
        @functools.wraps(fn)
        def run(*args, idempotency_key=None, **kwargs):
            run_id = f"{fn.__name__}:{idempotency_key}" if idempotency_key else None
            if run_id and _db()[JOB_RUNS].find_one({"_id": run_id, "status": "done"}):
                log.info("job=%s key=%s already done, skipping", fn.__name__, idempotency_key)
                return None
            result = fn(*args, **kwargs)
            if run_id:
                _db()[JOB_RUNS].update_one(
                    {"_id": run_id},
                    {"$set": {"status": "done",
                              "finished_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)}},
                    upsert=True)
            return result

        return dramatiq.actor(run, actor_name=fn.__name__, queue_name=queue, max_retries=max_retries,
                              time_limit=time_limit_seconds * 1000, min_backoff=min_backoff_ms,
                              max_backoff=max_backoff_ms)
    return decorator


def current_correlation_id():
    try:
        from flask import g, has_request_context
        if has_request_context():
            return getattr(g, "request_id", None)
    except Exception:  # pragma: no cover - flask always importable here
        pass
    return None


def enqueue(actor, *args, idempotency_key=None, correlation_id=None, delay_ms=None, **kwargs):
    """Send a job. Returns the Dramatiq message."""
    if idempotency_key is not None:
        kwargs["idempotency_key"] = idempotency_key
    options = {"correlation_id": correlation_id or current_correlation_id() or uuid.uuid4().hex}
    if delay_ms:
        options["delay"] = delay_ms
    return actor.send_with_options(args=args, kwargs=kwargs, **options)
