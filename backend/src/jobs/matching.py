"""Matching jobs (I-06.08): debounced recomputes and the nightly refresh (`social/matching.py`)."""
import logging

from jobs import _db, job
from social import matching

log = logging.getLogger("jobs.matching")


def _run(db, ids):
    count = 0
    for user_id in ids:
        try:
            matching.recompute_for(db, user_id)
            count += 1
        except Exception:                       # one bad list must not block the rest
            log.exception("match list recompute failed for one user")
    return count


@job(queue="default", max_retries=3, time_limit_seconds=240)
def recompute_due_matches():
    """Every minute: opt-ins and lists whose 10-minute debounce has passed."""
    db = _db()
    return _run(db, matching.due_user_ids(db))


@job(queue="default", max_retries=1, time_limit_seconds=3600)
def recompute_active_matches():
    """Nightly: every discoverable user active in the last 30 days."""
    db = _db()
    count = _run(db, matching.active_user_ids(db))
    log.info("match lists recomputed for %s users", count)
    return count


@job(queue="default", max_retries=3, time_limit_seconds=240)
def expire_social_invites():
    """Every 15 minutes (I-06.13): invites unanswered for 14 days → expired + a 90-day cooldown for the pair."""
    from social.cooldowns import expire_invites
    count = expire_invites(_db())
    if count:
        log.info("expired %s invites", count)
    return count


@job(queue="default", max_retries=1, time_limit_seconds=1800)
def purge_social_messages():
    """Daily (I-06.24): messages of contacts that ended 90+ days ago, unless an open report holds them."""
    from social.retention import purge_closed_conversations
    out = purge_closed_conversations(_db())
    log.info("social retention: %s", out)
    return out
