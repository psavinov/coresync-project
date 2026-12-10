"""Job metrics (OB-04): queue depth, last success of the periodic jobs, scheduler liveness.

* `JobMetricsMiddleware` records `coresync_job_last_success_timestamp_seconds{job}` and `…_last_duration_seconds{job}`
  for the actors in the closed `PERIODIC_JOBS` list. A job that is a deliberate no-op without config (bounce mailbox,
  support mailbox, embeddings) still records a success, so `JobOverdue` measures the scheduler, not the feature.
  The value is also kept in a Redis hash, so a restarted worker (or another replica) still exports it.
* `Sampler` (a thread in the worker process, every `INTERVAL` seconds) sets `coresync_jobs_queue_depth{queue,state}`
  from three cheap Redis calls per queue and re-exports the hash above. Nothing here is per message or per user.
"""
import logging
import threading
import time

from dramatiq.middleware import Middleware

import metrics
from metrics.definitions import PERIODIC_JOBS, QUEUES

log = logging.getLogger("jobs.observability")

HASH_KEY = "coresync:metrics:job_last_success"      # field = job, value = "<unix time>|<duration seconds>"
INTERVAL = 15.0
_local = threading.local()


def queue_depths(client, namespace):
    """{(queue, state): n} straight from the Redis broker keys (ready list, delayed hash, dead-letter sorted set)."""
    pipe = client.pipeline()
    for queue in QUEUES:
        pipe.llen(f"{namespace}:{queue}")
        pipe.hlen(f"{namespace}:{queue}.DQ.msgs")
        pipe.zcard(f"{namespace}:{queue}.XQ")
    values = pipe.execute()
    out = {}
    for i, queue in enumerate(QUEUES):
        out[(queue, "ready")], out[(queue, "delayed")], out[(queue, "dead")] = values[3 * i:3 * i + 3]
    return out


def export_last_success(client):
    for job, raw in (client.hgetall(HASH_KEY) or {}).items():
        job = job.decode() if isinstance(job, bytes) else job
        if job not in PERIODIC_JOBS:
            continue
        raw = raw.decode() if isinstance(raw, bytes) else raw
        timestamp, _, duration = raw.partition("|")
        metrics.set_gauge("job_last_success_timestamp_seconds", float(timestamp), job=job)
        if duration:
            metrics.set_gauge("job_last_duration_seconds", float(duration), job=job)


def sample(broker):
    client = getattr(broker, "client", None)
    if client is None:
        return
    for (queue, state), n in queue_depths(client, broker.namespace).items():
        metrics.set_gauge("jobs_queue_depth", n, queue=queue, state=state)
    export_last_success(client)


class Sampler(threading.Thread):
    def __init__(self, broker, interval=INTERVAL):
        super().__init__(name="metrics-sampler", daemon=True)
        self.broker, self.interval, self.stop_event = broker, interval, threading.Event()

    def run(self):
        while not self.stop_event.is_set():
            try:
                sample(self.broker)
            except Exception as exc:                       # Redis down: keep the last values, try again
                metrics.count("redis_errors_total", component="broker")
                log.warning("queue metrics unavailable (%s)", exc.__class__.__name__)
            self.stop_event.wait(self.interval)


class JobMetricsMiddleware(Middleware):
    def before_process_message(self, broker, message):
        _local.started = time.monotonic()

    def after_process_message(self, broker, message, *, result=None, exception=None):
        started = getattr(_local, "started", None)
        if exception is not None or started is None or message.actor_name not in PERIODIC_JOBS:
            return
        duration = time.monotonic() - started
        now = time.time()
        metrics.set_gauge("job_last_success_timestamp_seconds", now, job=message.actor_name)
        metrics.set_gauge("job_last_duration_seconds", duration, job=message.actor_name)
        client = getattr(broker, "client", None)
        if client is not None:
            try:
                client.hset(HASH_KEY, message.actor_name, f"{now:.3f}|{duration:.3f}")
            except Exception:                              # only the restart-proof copy is lost
                metrics.count("redis_errors_total", component="broker")

    def after_worker_boot(self, broker, worker):
        if metrics.enabled_by_env() and getattr(broker, "client", None) is not None:
            self.sampler = Sampler(broker)
            self.sampler.start()

    def before_worker_shutdown(self, broker, worker):
        sampler = getattr(self, "sampler", None)
        if sampler is not None:
            sampler.stop_event.set()
