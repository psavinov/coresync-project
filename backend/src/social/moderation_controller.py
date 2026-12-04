"""Moderation API (I-06.19, plans/06 §6.4, §6.6), for staff with `moderation.access` (moderators and admins). Every
call goes through `admin_required("moderation.access")` (MFA, recent login, rate limit, `admin.call` audit entry).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/social/reports?status=&target_user=&reporter=&before=&limit=` | Reports, newest first; `next_before` pages |
| `GET /api/v1/admin/social/reports/<id>` | One report, the target's other reports (90 days) and social standing |
| `PATCH /api/v1/admin/social/reports/<id>` | `{status: reviewing|actioned|dismissed}`: sets `handled_by` / `handled_at` |
| `POST /api/v1/admin/users/<id>/suspend` | `{action: warn|suspend|ban|lift, days?, reason, report_id?}` |

Actions on a person: **warn** (an inbox notice, kept in `users.social_warnings`), **suspend** for 1–365 days, **ban**
(indefinite), **lift** (ends any suspension or ban). Suspend and ban purge their match lists at once and make every
`social.rules` check fail (SOCIAL_SUSPENDED). The person is told what happened and until when, never who reported
them. Audit entries: `report.view`, `report.lookup` (list filtered by a person), `report.update`, `social.warn`,
`social.suspend`, `social.ban`, `social.lift`, with before/after; report notes are never copied into the audit.
"""
import datetime as dt
import json
from typing import Annotated, Literal, Optional

from flask import Blueprint, g, request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from db.connection import get_db
from decorator.returns_json import returns_json
from notifications.service import notify
from rbac.admin import admin_required, record
from social import ABUSE_REPORTS
from social.matching import purge_user
from social.models import REPORT_STATUSES
from social.reports import INDEFINITE
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import utcnow

bp = Blueprint("social_moderation", __name__)
PREFIX = "/api/v1/admin/social/reports"
FEATURE = "moderation.access"
MAX_LIMIT = 100
HISTORY_DAYS = 90
MAX_DAYS = 365


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _report(doc):
    return {k: doc.get(k) for k in ("reporter", "target_user", "context", "reason", "note", "ref_id", "status",
                                    "created_at", "handled_by", "handled_at")} | {"id": doc["_id"]}


def _standing(user):
    until = (user or {}).get("social_suspended_until")
    suspended = bool(until and until > utcnow())
    return {"suspended": suspended, "until": None if not suspended or until >= INDEFINITE else until,
            "banned": suspended and until >= INDEFINITE, "suspension": (user or {}).get("social_suspension"),
            "warnings": len((user or {}).get("social_warnings") or [])}


@bp.route(PREFIX, methods=["GET"])
@returns_json
@admin_required(FEATURE)
def list_reports():
    args = request.args
    query = {}
    if args.get("status"):
        if args["status"] not in REPORT_STATUSES:
            return error(400, "Unknown status.", code="VALIDATION_ERROR", fields=[{"field": "status", "rule": "enum"}])
        query["status"] = args["status"]
    for key in ("target_user", "reporter"):
        if args.get(key):
            query[key] = args[key][:64]
    if args.get("before"):
        try:
            query["created_at"] = {"$lt": dt.datetime.fromisoformat(args["before"])}
        except ValueError:
            return error(400, "Invalid before.", code="VALIDATION_ERROR", fields=[{"field": "before", "rule": "datetime"}])
    try:
        limit = max(1, min(MAX_LIMIT, int(args.get("limit") or 50)))
    except ValueError:
        limit = 50
    if query.get("target_user") or query.get("reporter"):
        record(get_db(), "report.lookup", "user", query.get("target_user") or query.get("reporter"))
    docs = list(get_db()[ABUSE_REPORTS].find(query).sort([("created_at", -1), ("_id", -1)]).limit(limit + 1))
    items = [_report(d) for d in docs[:limit]]
    return _dump({"items": items, "next_before": items[-1]["created_at"].isoformat() if len(docs) > limit else None})


@bp.route(f"{PREFIX}/<report_id>", methods=["GET"])
@returns_json
@admin_required(FEATURE)
def get_report(report_id):
    db = get_db()
    doc = db[ABUSE_REPORTS].find_one({"_id": report_id})
    if doc is None:
        return not_found("Report")
    record(db, "report.view", "abuse_report", report_id)
    history, standing = [], None
    if doc.get("target_user"):
        since = utcnow() - dt.timedelta(days=HISTORY_DAYS)
        history = [_report(d) for d in db[ABUSE_REPORTS].find(
            {"target_user": doc["target_user"], "_id": {"$ne": report_id}, "created_at": {"$gte": since}},
            {"note": 0}).sort("created_at", -1).limit(MAX_LIMIT)]
        standing = _standing(db.users.find_one({"_id": doc["target_user"]}, {
            "social_suspended_until": 1, "social_suspension": 1, "social_warnings": 1}))
    return _dump({"report": _report(doc), "other_reports": history, "target_standing": standing})


class ReportUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["reviewing", "actioned", "dismissed"]


@bp.route(f"{PREFIX}/<report_id>", methods=["PATCH"])
@returns_json
@admin_required(FEATURE)
def update_report(report_id):
    body = ReportUpdate(**json_body())
    db = get_db()
    doc = db[ABUSE_REPORTS].find_one({"_id": report_id})
    if doc is None:
        return not_found("Report")
    now = utcnow()
    db[ABUSE_REPORTS].update_one({"_id": report_id}, {"$set": {
        "status": body.status, "handled_by": g.current_user["_id"], "handled_at": now}})
    record(db, "report.update", "abuse_report", report_id, {"status": doc["status"]}, {"status": body.status})
    return _dump(_report(db[ABUSE_REPORTS].find_one({"_id": report_id})))


class Sanction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["warn", "suspend", "ban", "lift"]
    days: Optional[int] = Field(default=None, ge=1, le=MAX_DAYS)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    report_id: Optional[Annotated[str, StringConstraints(max_length=64)]] = None


@bp.route("/api/v1/admin/users/<user_id>/suspend", methods=["POST"])
@returns_json
@admin_required(FEATURE)
def sanction_user(user_id):
    body = Sanction(**json_body())
    db = get_db()
    user = db.users.find_one({"_id": user_id}, {"social_suspended_until": 1, "social_suspension": 1})
    if user is None:
        return not_found("User")
    if user_id == g.current_user["_id"]:
        return error(400, "You can't moderate your own account.", code="VALIDATION_ERROR")
    if body.action == "suspend" and body.days is None:
        return error(400, "Say for how many days.", code="VALIDATION_ERROR", fields=[{"field": "days", "rule": "required"}])
    now, me = utcnow(), g.current_user["_id"]
    before = {"until": user.get("social_suspended_until")}
    entry = {"at": now, "reason": body.action if body.action != "warn" else "warning", "by": me,
             "note": body.reason, "report_id": body.report_id}
    if body.action == "warn":
        db.users.update_one({"_id": user_id}, {"$push": {"social_warnings": entry}})
        notify(user_id, "system.notice", "SOCIAL_WARNING", priority="high", db=db)
        after = before
    elif body.action == "lift":
        db.users.update_one({"_id": user_id}, {"$unset": {"social_suspended_until": ""},
                                               "$set": {"social_suspension": {**entry, "reason": "lifted"}}})
        notify(user_id, "system.notice", "SOCIAL_RESTORED", db=db)
        after = {"until": None}
    else:
        until = INDEFINITE if body.action == "ban" else now + dt.timedelta(days=body.days)
        db.users.update_one({"_id": user_id}, {"$set": {"social_suspended_until": until, "social_suspension": entry}})
        purge_user(db, user_id)
        if body.action == "ban":
            notify(user_id, "system.notice", "SOCIAL_BANNED", priority="high", db=db)
        else:
            notify(user_id, "system.notice", "SOCIAL_SUSPENDED", {"until": until.date().isoformat()}, priority="high", db=db)
        after = {"until": until}
    if body.report_id:
        db[ABUSE_REPORTS].update_one({"_id": body.report_id, "target_user": user_id}, {"$set": {
            "status": "actioned", "handled_by": me, "handled_at": now}})
    record(db, f"social.{body.action}", "user", user_id, before, {**after, "report_id": body.report_id})
    fresh = db.users.find_one({"_id": user_id}, {"social_suspended_until": 1, "social_suspension": 1,
                                                 "social_warnings": 1})
    return _dump(_standing(fresh))
