"""Data retention (I-13.12, docs/privacy/retention.md): inactive accounts are warned at 18 months and deleted
at 24; operational records without a TTL are purged. Run daily by jobs/retention.py; `dry_run=True` reports what
would happen without changing anything.

Activity = `users.last_active_at`, refreshed (at most daily) when a session starts or is refreshed.
"""
import datetime as dt
import logging

from util.time_util import format_email_date, utcnow

log = logging.getLogger(__name__)

WARN_AFTER = dt.timedelta(days=548)          # 18 months
DELETE_AFTER = dt.timedelta(days=730)        # 24 months
NOTICE_PERIOD = dt.timedelta(days=30)        # at least this long between the warning and deletion
DELIVERIES_KEEP = dt.timedelta(days=90)
JOB_RUNS_KEEP = dt.timedelta(days=30)
ORPHAN_TICKETS_KEEP = dt.timedelta(days=365)  # SF-036: tickets without an account, after their last message
TOUCH_EVERY = dt.timedelta(days=1)
BATCH = 500


def touch(db, user_id, now=None):
    """Record activity (at most once a day per user); clears an inactivity warning."""
    now = now or utcnow()
    db.users.update_one({"_id": user_id, "$or": [{"last_active_at": None}, {"last_active_at": {"$lt": now - TOUCH_EVERY}}]},
                        {"$set": {"last_active_at": now}, "$unset": {"retention_warned_at": ""}})


def _last_active(user):
    return user.get("last_active_at") or user.get("create_date")


def run(db, now=None, dry_run=False):
    from util.account_deletion import erase_user_data
    from flask import current_app
    now = now or utcnow()
    report = {"warned": [], "deleted": [], "purged": {}}
    fields = {"email": 1, "name": 1, "language": 1, "last_active_at": 1, "create_date": 1, "retention_warned_at": 1}
    # Only users with something to do: not warned yet, or past 24 months with the notice period over. Users who
    # were warned and are still waiting don't count against the batch, so they can't starve the rest (SF-034).
    due = {"last_active_at": {"$lt": now - WARN_AFTER},
           "$or": [{"retention_warned_at": None},
                   {"last_active_at": {"$lt": now - DELETE_AFTER}, "retention_warned_at": {"$lte": now - NOTICE_PERIOD}}]}
    for user in db.users.find(due, fields).sort("last_active_at", 1).limit(BATCH):
        last = _last_active(user)
        warned = user.get("retention_warned_at")
        if last < now - DELETE_AFTER and warned and warned <= now - NOTICE_PERIOD:
            report["deleted"].append(user["_id"])
            if not dry_run:
                db.users.delete_one({"_id": user["_id"]})
                erase_user_data(db, user["_id"], current_app.config["secret_key"],
                                current_app.config.get("secret_key_previous"), reason="retention")
        elif not warned:
            report["warned"].append(user["_id"])
            if not dry_run:
                _warn(db, user, last + DELETE_AFTER if last + DELETE_AFTER > now + NOTICE_PERIOD else now + NOTICE_PERIOD, now)
    purge = {"deliveries": ({"updated_at": {"$lt": now - DELIVERIES_KEEP}}),
             "job_runs": ({"finished_at": {"$lt": now - JOB_RUNS_KEEP}}),
             # Account-owned tickets go with the account; mail from non-users (or unverified senders) has no account
             # to follow, so it ends a year after the last message (SF-036).
             "support_tickets": ({"user_id": None, "last_message_at": {"$lt": now - ORPHAN_TICKETS_KEEP}})}
    for collection, query in purge.items():
        report["purged"][collection] = (db[collection].count_documents(query) if dry_run
                                        else db[collection].delete_many(query).deleted_count)
    log.info("retention%s: %s warned, %s deleted, purged %s", " (dry run)" if dry_run else "",
             len(report["warned"]), len(report["deleted"]), report["purged"])
    return report


def _warn(db, user, delete_on, now):
    from auth.verification import app_link
    from email_delivery.outbox import send_email_later
    db.users.update_one({"_id": user["_id"]}, {"$set": {"retention_warned_at": now}})
    lang = user.get("language") or "en"
    send_email_later("account_inactive", user["email"], lang,
                     {"name": user.get("name") or "", "date": format_email_date(delete_on, lang),
                      "link": app_link("/?login=1")}, category="transactional")
