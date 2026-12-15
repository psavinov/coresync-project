"""Built-in maintenance jobs."""
import logging
import socket
import time

import metrics

from jobs import _db, job
from util.time_util import utcnow

log = logging.getLogger(__name__)


@job(queue="default", max_retries=0, time_limit_seconds=30)
def worker_heartbeat():
    """Periodic example job: records that a worker processed a message (used to spot dead workers)."""
    _db().worker_heartbeats.update_one(
        {"_id": socket.gethostname()},
        {"$set": {"at": utcnow()}},
        upsert=True)
    metrics.set_gauge("worker_heartbeat_timestamp_seconds", time.time())     # OB-04: per replica via `instance`


class DataConsistencyError(Exception):
    """Raised (and caught) only to record a nightly consistency finding as an error group (BR-03)."""


@job(queue="default", max_retries=0, time_limit_seconds=600)
def check_consistency():
    """BR-03: nightly cross-collection checks; a finding becomes an error group, so ops are emailed the first time."""
    from util.consistency import run_checks, summary
    from util.error_tracking import capture_exception
    found = run_checks(_db())
    if found:
        log.warning("data consistency: %s", summary(found))
        try:
            raise DataConsistencyError(summary(found))
        except DataConsistencyError as exc:
            capture_exception(exc, source="worker", context={"job": "check_consistency"})
    return {name: info["count"] for name, info in found.items()}
