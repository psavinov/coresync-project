"""Abuse reports (I-06.18, plans/06 §6.6 "Reporting"): one tap, auto-hide, auto-suspend.

* `file_report` stores an `abuse_reports` row (one open report per reporter → target; a repeat returns the open one).
* **Auto-hide:** any report between two people hides them from each other in suggestions and invites, both ways
  (`social.rules` reason REPORTED), so the reported person can't retaliate through an invite either.
* **Auto-suspend:** when AUTO_SUSPEND_REPORTS *independent* people (distinct reporters who are themselves
  social-eligible: verified, 18+, account ≥ 7 days…) have reported the same person within WINDOW_DAYS, their social
  features are suspended pending review: `users.social_suspended_until = datetime.max` (eligibility then says
  SOCIAL_SUSPENDED, so every `social.rules` check fails) and their match-candidate rows are purged at once, both
  directions. Moderators lift it (moderation admin task). The reported person is never told who reported them.

Threshold and window: config `social_auto_suspend_reports` (env SOCIAL_AUTO_SUSPEND_REPORTS, default 3) and
WINDOW_DAYS = 30.
"""
import datetime as dt
import logging
import uuid

from social import ABUSE_REPORTS, MATCH_CANDIDATES
from social.eligibility import social_eligibility
from social.models import AbuseReport
from util.time_util import utcnow

log = logging.getLogger(__name__)
DEFAULT_AUTO_SUSPEND_REPORTS = 3
WINDOW_DAYS = 30
INDEFINITE = dt.datetime(9999, 12, 31)


def auto_suspend_threshold(config=None):
    try:
        return max(1, int((config or {}).get("social_auto_suspend_reports") or DEFAULT_AUTO_SUSPEND_REPORTS))
    except (TypeError, ValueError):
        return DEFAULT_AUTO_SUSPEND_REPORTS


def reported_either_way(db, a, b):
    return db[ABUSE_REPORTS].count_documents(
        {"$or": [{"reporter": a, "target_user": b}, {"reporter": b, "target_user": a}]}, limit=1) > 0


def independent_reporters(db, target_id, now=None):
    now = now or utcnow()
    since = now - dt.timedelta(days=WINDOW_DAYS)
    reporters = db[ABUSE_REPORTS].distinct("reporter", {"target_user": target_id, "created_at": {"$gte": since},
                                                        "status": {"$ne": "dismissed"}})
    return [r for r in reporters if social_eligibility(db, r, now).eligible]


def suspend(db, user_id, now=None, until=INDEFINITE, reason="auto_reports"):
    now = now or utcnow()
    db.users.update_one({"_id": user_id}, {"$set": {"social_suspended_until": until,
                                                     "social_suspension": {"at": now, "reason": reason}}})
    db[MATCH_CANDIDATES].delete_many({"$or": [{"user_id": user_id}, {"candidate_id": user_id}]})


def file_report(db, reporter_id, target_id, context, reason, note=None, ref_id=None, config=None, now=None):
    """Returns (report document, created?, suspended_now?)."""
    now = now or utcnow()
    existing = db[ABUSE_REPORTS].find_one({"reporter": reporter_id, "target_user": target_id,
                                           "status": {"$in": ["open", "reviewing"]}})
    if existing:
        return existing, False, False
    doc = AbuseReport(_id=uuid.uuid4().hex, reporter=reporter_id, target_user=target_id, context=context,
                      reason=reason, note=note, ref_id=ref_id, created_at=now).to_bson()
    db[ABUSE_REPORTS].insert_one(doc)
    db[MATCH_CANDIDATES].delete_many({"$or": [{"user_id": reporter_id, "candidate_id": target_id},
                                              {"user_id": target_id, "candidate_id": reporter_id}]})   # auto-hide
    suspended = False
    target = db.users.find_one({"_id": target_id}, {"social_suspended_until": 1}) or {}
    already = (target.get("social_suspended_until") or dt.datetime.min) > now
    if not already and len(independent_reporters(db, target_id, now)) >= auto_suspend_threshold(config):
        suspend(db, target_id, now)
        suspended = True
        log.warning("social features auto-suspended after independent reports")
    return doc, True, suspended
