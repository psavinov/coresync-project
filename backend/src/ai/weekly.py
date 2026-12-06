"""Weekly AI review summary (I-16.09, plans/16 §16.1 #3): 3–4 sentences after the weekly report snapshot.

The weekly snapshot (report/weekly.py, Sunday 18:00 local) enqueues `jobs.ai.create_weekly_ai_summary` for users who
opted in; the job calls `create_summary()`, which:

* runs only for **active, opted-in** users whose plan includes AI drafts (`ai.requests_per_day` ≠ 0) while the kill
  switch is off; it doesn't use up the daily quota (it's a background job, `quota=False`);
* is idempotent: a report that already has `ai_summary` is left alone;
* stores the result on the report document (`reports.ai_summary`), so it's deleted with the report / the account;
* tells the user in the app (`insight.new`, code `AI_WEEKLY_SUMMARY`); email follows their notification
  preferences and the weekly digest (I-11.08). A safety (`resources`) answer is stored but not announced.

`latest(db, user_id)` is what `GET /users/<id>/ai/weekly-summary` returns.
"""
import datetime as dt
import logging

from ai import access, service
from ai.adapter import BACKGROUND_TIMEOUT_SECONDS
from rbac.service import compute
from report.weekly import is_active
from util.time_util import utcnow

log = logging.getLogger(__name__)

FIELD = "ai_summary"
FRESH_DAYS = 8                       # older summaries aren't shown any more (next week's replaces them)


def wanted(db, user):
    """Cheap pre-check before enqueueing (the job checks everything again)."""
    return access.opted_in(user)


def create_summary(db, user_id, report_id, now=None):
    """Generate and store the summary for one weekly snapshot. Returns the stored summary or a reason string."""
    now = now or utcnow()
    user = db.users.find_one({"_id": user_id})
    report = db.reports.find_one({"_id": report_id, "user_id": user_id}, {"period": 1, "trigger": 1, FIELD: 1})
    if user is None or report is None:
        return "missing"
    if report.get(FIELD):
        return "exists"
    if not access.opted_in(user):
        return "not_opted_in"
    if compute(db, user_id, now)[0].limit(access.QUOTA) == 0:
        return "not_in_plan"
    if not is_active(db, user_id, now):
        return "inactive"
    today = dt.date.fromisoformat(report["period"]["to"])
    try:
        result = access.run(db, user, "weekly_summary", language=user.get("language") or "en", quota=False,
                            today=today, now=now, timeout=BACKGROUND_TIMEOUT_SECONDS)
    except access.Blocked as exc:
        return exc.reason                                     # killed (opt-in was checked above)
    except service.AIUnavailable as exc:
        log.warning("ai: weekly summary for %s unavailable: %s", user_id, exc)
        return "unavailable"
    summary = {"kind": result["kind"], "label": result["label"], "language": result["language"],
               "provider": result["provider"], "template_version": result["template_version"],
               "output": result["output"], "created_at": now}
    stored = db.reports.update_one({"_id": report_id, FIELD: {"$exists": False}}, {"$set": {FIELD: summary}})
    if not stored.modified_count:
        return "exists"
    if summary["kind"] == "draft":
        from notifications import producers
        producers.ai_weekly_summary(user_id, report_id, summary, db=db)
    return summary


def latest(db, user_id, now=None):
    """The newest weekly summary still fresh: `{report_id, week, created_at, kind, label, output, …}` or None."""
    since = (now or utcnow()) - dt.timedelta(days=FRESH_DAYS)
    doc = db.reports.find_one({"user_id": user_id, "trigger": "weekly", f"{FIELD}.created_at": {"$gte": since},
                               "hidden_at": None}, {FIELD: 1, "week": 1}, sort=[("created_at", -1)])
    if not doc:
        return None
    return {"report_id": doc["_id"], "week": doc.get("week"), **doc[FIELD]}
