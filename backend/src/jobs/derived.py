"""Derived profile signals jobs (I-05.20): the debounced recompute and the nightly sweep (`util/derived_signals.py`)."""
import logging

from jobs import _db, job
from util import derived_signals

log = logging.getLogger("jobs.derived")


@job(queue="default", max_retries=3, time_limit_seconds=240)
def recompute_due_profiles():
    """Every minute: profiles whose debounce window has passed."""
    db = _db()
    ids = derived_signals.due_user_ids(db)
    for user_id in ids:
        try:
            derived_signals.recompute(db, user_id)
        except Exception:                       # one bad profile must not block the rest; it stays due
            log.exception("derived signals failed for one profile")
    return len(ids)


@job(queue="default", max_retries=1, time_limit_seconds=3600)
def recompute_all_profiles():
    """Nightly: every profile (age brackets move on birthdays, streaks end on missed days)."""
    db = _db()
    count = 0
    for profile in db.profiles.find({}, {"_id": 1}):
        try:
            if derived_signals.recompute(db, profile["_id"]) is not None:
                count += 1
        except Exception:
            log.exception("derived signals failed for one profile")
    log.info("derived signals recomputed for %s profiles", count)
    return count
