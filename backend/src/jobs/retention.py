"""Data retention (I-13.12): daily warn / delete of inactive accounts and purge of old operational records."""
from jobs import _db, job


@job(queue="default", max_retries=1, time_limit_seconds=600)
def apply_retention(dry_run=False):
    from util.retention import run
    report = run(_db(), dry_run=dry_run)
    return {"warned": len(report["warned"]), "deleted": len(report["deleted"]), "purged": report["purged"]}
