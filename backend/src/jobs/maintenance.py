"""Built-in maintenance jobs."""
import datetime
import socket

from jobs import _db, job


@job(queue="default", max_retries=0, time_limit_seconds=30)
def worker_heartbeat():
    """Periodic example job: records that a worker processed a message (used to spot dead workers)."""
    _db().worker_heartbeats.update_one(
        {"_id": socket.gethostname()},
        {"$set": {"at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)}},
        upsert=True)
