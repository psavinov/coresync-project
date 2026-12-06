"""AI coaching jobs (plans/16): the weekly AI recap after the weekly report snapshot (I-16.09). See ai/weekly.py."""
from jobs import _db, job


@job(queue="default", max_retries=2, time_limit_seconds=120)
def create_weekly_ai_summary(user_id, report_id):
    from ai.weekly import create_summary
    result = create_summary(_db(), user_id, report_id)
    return result if isinstance(result, str) else "stored"
