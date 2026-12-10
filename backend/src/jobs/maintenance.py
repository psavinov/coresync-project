"""Built-in maintenance jobs."""
import socket
import time

import metrics

from jobs import _db, job
from util.time_util import utcnow


@job(queue="default", max_retries=0, time_limit_seconds=30)
def worker_heartbeat():
    """Periodic example job: records that a worker processed a message (used to spot dead workers)."""
    _db().worker_heartbeats.update_one(
        {"_id": socket.gethostname()},
        {"$set": {"at": utcnow()}},
        upsert=True)
    metrics.set_gauge("worker_heartbeat_timestamp_seconds", time.time())     # OB-04: per replica via `instance`
