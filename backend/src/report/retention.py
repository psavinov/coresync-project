"""Snapshot retention by role (I-02.20, plans/02 §2.7, plans/07 §7.8).

A user's plan sets `reports.history.max_snapshots` (newest N kept) and `reports.history.max_age_days`; `None` is
unlimited. A snapshot outside either limit is **hidden** first (`hidden_at`), not deleted: hidden snapshots don't
appear in the list, detail, compare or "why" endpoints, and are deleted only after `GRACE_DAYS`. If the user
upgrades again in the meantime, the next run un-hides whatever the new limits allow, so a downgrade never deletes
anything immediately.

Runs after every new snapshot (`apply_user`) and daily for every user with snapshots (jobs/report_retention.py).
"""
import datetime as dt
import logging

from rbac.service import compute
from util.time_util import utcnow

log = logging.getLogger(__name__)

COLLECTION = "reports"
GRACE_DAYS = 30
VISIBLE = {"hidden_at": None}          # add to every user-facing snapshot query


def limits(db, user_id, now=None):
    """(max_snapshots, max_age_days) for the user's plan, straight from the database (no cache)."""
    ent, _ = compute(db, user_id, now)
    return ent.limit("reports.history.max_snapshots"), ent.limit("reports.history.max_age_days")


def apply_user(db, user_id, now=None):
    """Hide over-limit snapshots, un-hide ones back within limits, delete ones hidden for GRACE_DAYS.
    Returns {"hidden": n, "restored": n, "deleted": n}."""
    now = now or utcnow()
    max_snapshots, max_age_days = limits(db, user_id, now)
    oldest_allowed = now - dt.timedelta(days=max_age_days) if max_age_days is not None else None
    docs = list(db[COLLECTION].find({"user_id": user_id}, {"created_at": 1, "hidden_at": 1}).sort("created_at", -1))

    keep, drop = [], []
    for rank, doc in enumerate(docs):
        over = (max_snapshots is not None and rank >= max_snapshots) or \
               (oldest_allowed is not None and doc["created_at"] < oldest_allowed)
        (drop if over else keep).append(doc)

    restore = [d["_id"] for d in keep if d.get("hidden_at") is not None]
    hide = [d["_id"] for d in drop if d.get("hidden_at") is None]
    expired = [d["_id"] for d in drop
               if d.get("hidden_at") is not None and d["hidden_at"] <= now - dt.timedelta(days=GRACE_DAYS)]
    if restore:
        db[COLLECTION].update_many({"_id": {"$in": restore}}, {"$unset": {"hidden_at": ""}})
    if hide:
        db[COLLECTION].update_many({"_id": {"$in": hide}}, {"$set": {"hidden_at": now}})
    if expired:
        db[COLLECTION].delete_many({"_id": {"$in": expired}, "user_id": user_id})
    return {"hidden": len(hide), "restored": len(restore), "deleted": len(expired)}


def run(db, now=None):
    """Every user with snapshots. Returns totals."""
    now = now or utcnow()
    totals = {"users": 0, "hidden": 0, "restored": 0, "deleted": 0}
    for user_id in db[COLLECTION].distinct("user_id"):
        counts = apply_user(db, user_id, now)
        totals["users"] += 1
        for key, value in counts.items():
            totals[key] += value
    log.info("report retention: %s", totals)
    return totals
