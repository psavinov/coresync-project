"""Nightly suggestion popularity (I-03.10): suggestion events → Bayesian-smoothed acceptance per template."""
from jobs import _db, job


@job(queue="default", max_retries=1, time_limit_seconds=600)
def update_suggestion_popularity():
    from suggestions.events import update_popularity
    return update_popularity(_db())
