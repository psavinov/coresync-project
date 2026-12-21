"""AI coaching jobs (plans/16): the weekly AI recap after the weekly report snapshot (I-16.09). See ai/weekly.py."""
from jobs import _db, job


@job(queue="default", max_retries=2, time_limit_seconds=120)
def create_weekly_ai_summary(user_id, report_id):
    from ai.weekly import create_summary
    result = create_summary(_db(), user_id, report_id)
    return result if isinstance(result, str) else "stored"


@job(queue="default", max_retries=1, time_limit_seconds=900)
def refresh_slip_risk_priors():
    """I-16.14: weekly global done rate per repeat rule (aggregate counts, no user ids) for the slip-risk prior."""
    from ai.risk import refresh_priors
    return {"rates": refresh_priors(_db())["rates"]}
