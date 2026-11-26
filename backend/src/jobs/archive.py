"""Archive purge (I-04.05): items archived more than 30 days ago are deleted for good."""
import logging

from jobs import _db, job

log = logging.getLogger("jobs.archive")


@job(queue="default", max_retries=3, time_limit_seconds=300)
def purge_archived():
    from util.archive import purge_archived as purge
    counts = purge(_db())
    log.info("purged archived items: %s", counts)
    return counts
