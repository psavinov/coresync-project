"""Check-in API (I-02.02, plans/02): mark an action occurrence done or skipped, undo it, list logs.

    POST   /users/<id>/actions/<action_id>/logs          {date: "YYYY-MM-DD", status: done|skipped, note?}
    DELETE /users/<id>/actions/<action_id>/logs/<date>   undo
    GET    /users/<id>/action-logs?from=&to=[&action_id=]
    GET    /users/<id>/missed-occurrences?days=7          due days without a check-in (weekly review, I-02.22)
Dates are the user's local calendar days. Only expected occurrences (the days the reminder shows) up to today
can be logged; archived and other users' actions are 404.
"""
import datetime as dt
import json

from flask import Blueprint, g, request

from ai import moderation, semantic, themes
from analytics import track
from db.connection import get_db
from metrics import count
from db.model.action_log import ActionLog
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from webhooks import service as webhooks
from util.action_logs import delete_check_in, list_logs, record_check_in
from util.archive import ACTIVE
from util.date_util import action_minutes, is_action_due
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from util.time_util import local_now, resolve_timezone
from util.idempotency import idempotent

bp = Blueprint("action_log", __name__)


def _parse_day(text, field="date"):
    try:
        return dt.date.fromisoformat(str(text)), None
    except (TypeError, ValueError):
        return None, error(400, f"`{field}` must be a date like 2024-05-10.", code="INVALID_DATE", params={"field": field})


def _owned_action(user_id, action_id):
    return get_db().actions.find_one({"_id": action_id, "user_id": user_id, **ACTIVE})


def _out(log):
    return ActionLog(**log).to_json()


@bp.route("/users/<user_id>/actions/<action_id>/logs", methods=["POST"])
@rate_limit(120, 60, "check_ins")
@returns_json
@token_required
@idempotent                                  # I-15.05
def check_in(user_id, action_id):
    action = _owned_action(user_id, action_id)
    if action is None:
        return not_found("Action")
    body = json_body()
    day, problem = _parse_day(body.get("date"))
    if problem:
        return problem
    today = local_now(resolve_timezone(g.current_user)).date()
    if day > today:
        return error(400, "You can only check in up to today.", code="FUTURE_OCCURRENCE")
    try:
        due = is_action_due(action, day)
    except ValueError:
        due = False
    if not due:
        return error(400, "This action isn't scheduled on that day.", code="NOT_AN_OCCURRENCE",
                     params={"date": day.isoformat()})
    note = body.get("note")
    # I-16.15: a note is the user's own text; a crisis phrase gets the calm resources card (nothing about the match
    # is stored or tracked), and only then is it never read for a theme.
    crisis = (moderation.classify([note], moderation.CRISIS, embedder=semantic.embedder_for(g.current_user))
              if isinstance(note, str) and note.strip() else None)
    inferred = None
    if (not crisis and not body.get("reason") and body.get("status") == "skipped" and isinstance(note, str)
            and g.current_user.get("ai_opt_in")):
        found = themes.infer(note)
        inferred = found[:2] if found else None
    log, created = record_check_in(get_db(), user_id, action, day.isoformat(), body.get("status"), note,
                                   reason=body.get("reason"), inferred=inferred)
    track("check_in_recorded", {"action_id": action_id, "status": log["status"],
                                **({"reason": log["reason"]} if log.get("reason") else {})}, user_id=user_id)
    count("check_ins_total", status=log["status"])                     # OB-11
    if log["status"] == "done":                                        # I-15.13: once per action and day
        webhooks.emit(get_db(), user_id, "action.completed",
                      {"action_id": action_id, "goal_id": action.get("goal_id"), "value_id": action.get("value_id"),
                       "summary": action.get("summary"), "date": day.isoformat()},
                      natural_key=f"{action_id}:{day.isoformat()}")
    out = _out(log)
    if crisis:
        out = json.dumps({**json.loads(out), "support": moderation.resources(crisis, g.current_user.get("language"))})
    return out, 201 if created else 200


@bp.route("/users/<user_id>/actions/<action_id>/logs/<date>", methods=["DELETE"])
@returns_json
@token_required
def undo_check_in(user_id, action_id, date):
    if _owned_action(user_id, action_id) is None:
        return not_found("Action")
    day, problem = _parse_day(date)
    if problem:
        return problem
    if not delete_check_in(get_db(), user_id, action_id, day.isoformat()):
        return not_found("Check-in")
    return json.dumps({"deleted": True, "action_id": action_id, "date": day.isoformat()})


@bp.route("/users/<user_id>/action-logs", methods=["GET"])
@returns_json
@token_required
def get_action_logs(user_id):
    bounds = {}
    for field in ("from", "to"):
        if request.args.get(field):
            day, problem = _parse_day(request.args[field], field)
            if problem:
                return problem
            bounds[field] = day.isoformat()
    logs = list_logs(get_db(), user_id, bounds.get("from"), bounds.get("to"), request.args.get("action_id"))
    return json.dumps(logs, default=custom_json_util)


MISSED_MAX_DAYS = 14


@bp.route("/users/<user_id>/missed-occurrences", methods=["GET"])
@returns_json
@token_required
def get_missed_occurrences(user_id):
    """Occurrences due in the last `days` (1–14) local days before today with no check-in, oldest first
    (I-02.22 weekly review: check them in or skip them in bulk; I-04.29: "Catch up" on Today). Archived actions don't count."""
    from report.occurrences import SCHEDULE_FIELDS, occurrences
    try:
        days = int(request.args.get("days", 7))
    except ValueError:
        days = 0
    if not 1 <= days <= MISSED_MAX_DAYS:
        return error(400, f"`days` must be 1–{MISSED_MAX_DAYS}.", code="VALIDATION_ERROR",
                     fields=[{"field": "days", "rule": "range", "params": {"min": 1, "max": MISSED_MAX_DAYS}}])
    today = local_now(resolve_timezone(g.current_user)).date()
    start, end = today - dt.timedelta(days=days), today - dt.timedelta(days=1)
    actions = list(get_db().actions.find({"user_id": user_id, **ACTIVE},
                                         {"goal_id": 1, "value_id": 1, "summary": 1, **SCHEDULE_FIELDS}))
    logged = {(log["action_id"], log["occurrence_date"]) for log in list_logs(get_db(), user_id, start.isoformat(),
                                                                               end.isoformat())}
    missed = [{"action_id": a["_id"], "goal_id": a.get("goal_id"), "value_id": a.get("value_id"),
               "summary": a.get("summary"), "date": day.isoformat(), "repeat": bool(a.get("repeat")),
               "start_date": a["start_date"], "duration_minutes": action_minutes(a)}
              for a in actions for day in occurrences(a, start, end) if (a["_id"], day.isoformat()) not in logged]
    missed.sort(key=lambda m: (m["date"], m["summary"] or ""))
    return json.dumps(missed, default=custom_json_util)


FOLLOW_THROUGH_DAYS = (7, 28)


@bp.route("/users/<user_id>/follow-through", methods=["GET"])
@returns_json
@token_required
def get_follow_through(user_id):
    """Expected / done / skipped occurrences per value and goal over the last `days` (7 or 28) local days, ending
    today (I-04.07 value cards). Archived actions don't count."""
    from report.occurrences import SCHEDULE_FIELDS, aggregate
    try:
        days = int(request.args.get("days", FOLLOW_THROUGH_DAYS[0]))
    except ValueError:
        days = 0
    if days not in FOLLOW_THROUGH_DAYS:
        return error(400, "`days` must be 7 or 28.", code="VALIDATION_ERROR",
                     fields=[{"field": "days", "rule": "one_of", "params": {"values": list(FOLLOW_THROUGH_DAYS)}}])
    today = local_now(resolve_timezone(g.current_user)).date()
    start = today - dt.timedelta(days=days - 1)
    actions = list(get_db().actions.find({"user_id": user_id, **ACTIVE},
                                         {"goal_id": 1, "value_id": 1, **SCHEDULE_FIELDS}))
    logs = list_logs(get_db(), user_id, start.isoformat(), today.isoformat())
    result = aggregate(actions, logs, start, today)
    return json.dumps({"from": start.isoformat(), "to": today.isoformat(), "values": result["values"],
                       "goals": result["goals"], "total": result["total"]}, default=custom_json_util)
