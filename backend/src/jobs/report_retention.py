"""Report snapshot retention by role (I-02.20): daily hide / un-hide / delete, see report/retention.py."""
from jobs import _db, job


@job(queue="default", max_retries=3, time_limit_seconds=600)
def apply_report_retention():
    from report.retention import run
    return run(_db())
