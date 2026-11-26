from analytics import track
import json
from db.connection import get_db
from util.json_util import custom_json_util
from util.archive import ACTIVE
from report import rules
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from flask import Blueprint, g, request

import datetime as dt
from report import engine, insights as report_insights
from report import store as report_store
from util.rate_limit import rate_limit
from util import insight_dismissals
from util.http import error
from util.time_util import utcnow

from util.time_util import local_now, resolve_timezone

bp = Blueprint("report", __name__)

@bp.route("/users/<user_id>/report", methods=["GET"])
@returns_json
@token_required
def generate_report(user_id):
    """v2 payload by default (I-02.08); `?v=1` keeps the legacy payload until the new report page ships."""
    if request.args.get("v") == "1":
        return legacy_report(user_id)
    return report_v2(user_id)


def report_v2(user_id):
    db = get_db()
    today = local_now(resolve_timezone(g.current_user)).date()
    values, goals, actions, logs = report_store.load_inputs(db, user_id, today)

    metrics = engine.compute(values, goals, actions, logs, today)
    found = report_insights.without_dismissed(report_insights.build(values, goals, actions, logs, today),
                                              insight_dismissals.active(db, user_id))   # I-02.16
    track("report_generated", {"trigger": "manual", "insights": len(found["problems"])}, user_id=user_id)
    inputs = metrics.pop("inputs")
    return json.dumps({
        "algorithm_version": metrics.pop("algorithm_version"),
        "metrics": metrics,
        "insights": found,
        "inputs_summary": {"today": inputs["today"], "follow_through": inputs["follow_through"],
                           "counts": {"values": len(values), "goals": len(goals), "actions": len(actions),
                                      "logs": len(logs)},
                           "rules": inputs["rules"]},
    }, default=custom_json_util), 200


def legacy_report(user_id):
    # Archived values and goals are not report inputs (I-04.05).
    values_cursor = get_db().values.find({"user_id": user_id, **ACTIVE})
    values = [value for value in values_cursor]
    goals_cursor = get_db().goals.find({"user_id": user_id, **ACTIVE})
    goals = [goal for goal in goals_cursor]


    values_without_goals = list(filter(lambda value: value["_id"] not in [goal["value_id"] for goal in goals], values))
    now = local_now(resolve_timezone(g.current_user))  # deadlines are the user's local dates (BE-18)
    expired_goals = [goal for goal in goals if goal.get("deadline") is not None and goal["deadline"] < now]
    # BE-07: targets are omitted from the document when never set, so use .get().
    goals_without_min = [goal for goal in goals if not goal.get("min")]
    goals_without_mid = [goal for goal in goals if not goal.get("mid")]
    goals_without_max = [goal for goal in goals if not goal.get("max")]
    # A "lifetime" goal is one without a deadline.
    values_with_too_many_goals = [
        value for value in values
        if sum(1 for goal in goals if goal["value_id"] == value["_id"] and goal.get("deadline") is None) > rules.TOO_MANY_ONGOING_GOALS
    ]
    values_coefficients = dict()

    many_high_priority_goals = sum(1 for goal in goals if "weight" in goal and goal["weight"] >= rules.HIGH_IMPORTANCE) > len(goals) * rules.MANY_HIGH_PRIORITY_SHARE
    many_low_priority_values = sum(1 for value in values if "weight" in value and value["weight"] <= rules.LOW_IMPORTANCE) > len(values) * rules.MANY_LOW_PRIORITY_SHARE
    many_low_priority_goals = sum(1 for goal in goals if "weight" in goal and goal["weight"] <= rules.LOW_IMPORTANCE) > len(goals) * rules.MANY_LOW_PRIORITY_SHARE

    for value in values:
        value_goals = list(filter(lambda goal: goal["value_id"] == value["_id"], goals))
        if len(value_goals) > 0:
            value_coefficient = abs(value.get("weight", 0) - sum(goal.get("weight", 0) for goal in value_goals) / len(value_goals))
            values_coefficients[value["_id"]] = value_coefficient

    flagged = [values_without_goals, expired_goals, goals_without_min, goals_without_mid, goals_without_max,
               values_with_too_many_goals]
    insights = sum(1 for items in flagged if items) + sum(
        (many_high_priority_goals, many_low_priority_values, many_low_priority_goals))
    track("report_generated", {"trigger": "manual", "insights": insights}, user_id=user_id)

    return json.dumps({
        "values": values,
        "goals": goals,
        "values_without_goals": [value["_id"] for value in values_without_goals],
        "expired_goals": [goal["_id"] for goal in expired_goals],
        "goals_without_min": [goal["_id"] for goal in goals_without_min],
        "goals_without_mid": [goal["_id"] for goal in goals_without_mid],
        "goals_without_max": [goal["_id"] for goal in goals_without_max],
        "values_coefficients": values_coefficients,
        "values_with_too_many_goals": [value["_id"] for value in values_with_too_many_goals],
        "many_high_priority_goals": many_high_priority_goals,
        "many_low_priority_values": many_low_priority_values,
        "many_low_priority_goals": many_low_priority_goals
    }, default = custom_json_util), 200


INSIGHT_CODES = tuple(rules.SEVERITY)
DISMISS_PATH = "/users/<user_id>/insights/<code>/<entity_id>/dismiss"


@bp.route(DISMISS_PATH, methods=["PUT"])
@returns_json
@token_required
def dismiss_insight(user_id, code, entity_id):
    """Hide one insight entity (or `_` = the whole insight) until `until` (ISO time; default 30 days, max a year)."""
    if code not in INSIGHT_CODES:
        return error(404, "Unknown insight.", code="NOT_FOUND")
    body = request.get_json(silent=True) or {}
    until = None
    if body.get("until"):
        try:
            until = dt.datetime.fromisoformat(str(body["until"]).replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return error(400, "`until` must be an ISO date-time.", code="INVALID_DATE", params={"field": "until"})
        if until <= utcnow():
            return error(400, "`until` must be in the future.", code="INVALID_DATE", params={"field": "until"})
    until = insight_dismissals.dismiss(get_db(), user_id, code, entity_id, until)
    return json.dumps({"code": code, "entity_id": entity_id, "until": until}, default=custom_json_util), 200


@bp.route(DISMISS_PATH, methods=["DELETE"])
@returns_json
@token_required
def restore_insight(user_id, code, entity_id):
    insight_dismissals.restore(get_db(), user_id, code, entity_id)
    return json.dumps({"code": code, "entity_id": entity_id, "restored": True}), 200


# --- snapshots (I-02.17) ------------------------------------------------------------------------------------------

SNAPSHOTS_PER_DAY = 5
DAY_SECONDS = 86400

@bp.route("/users/<user_id>/reports", methods=["POST"])
@rate_limit(SNAPSHOTS_PER_DAY, DAY_SECONDS, "report_snapshot")
@returns_json
@token_required
def create_report_snapshot(user_id):
    today = local_now(resolve_timezone(g.current_user)).date()
    doc = report_store.create_snapshot(get_db(), user_id, today, "manual")
    return json.dumps(report_store.summary(doc), default=custom_json_util), 201


@bp.route("/users/<user_id>/reports", methods=["GET"])
@returns_json
@token_required
def list_report_snapshots(user_id):
    before = None
    if request.args.get("before"):
        try:
            before = dt.datetime.fromisoformat(request.args["before"].replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return error(400, "`before` must be an ISO date-time.", code="INVALID_DATE", params={"field": "before"})
    try:
        limit = int(request.args.get("limit", report_store.LIST_LIMIT))
    except ValueError:
        limit = report_store.LIST_LIMIT
    return json.dumps(report_store.list_snapshots(get_db(), user_id, limit, before), default=custom_json_util), 200


def _pair(user_id, a_id, b_id):
    docs = [get_db().reports.find_one({"_id": rid, "user_id": user_id}) for rid in (a_id, b_id)]
    if None in docs:
        return None
    return sorted(docs, key=lambda d: d["created_at"])


@bp.route("/users/<user_id>/reports/compare", methods=["GET"])
@returns_json
@token_required
def compare_report_snapshots(user_id):
    """I-02.19: diff of two snapshots (older first, whatever the order of `a` and `b`)."""
    from report.compare import diff
    pair = _pair(user_id, request.args.get("a"), request.args.get("b"))
    if pair is None:
        return error(404, "Report not found.", code="NOT_FOUND")
    return json.dumps(diff(*pair), default=custom_json_util), 200


@bp.route("/users/<user_id>/reports/why", methods=["GET"])
@returns_json
@token_required
def explain_score_change(user_id):
    """I-02.24: why the score changed between the latest two snapshots (or `?a=&b=`)."""
    from report.compare import explain
    from util.change_log import COLLECTION as CHANGES
    if request.args.get("a") and request.args.get("b"):
        pair = _pair(user_id, request.args["a"], request.args["b"])
    else:
        latest = list(get_db().reports.find({"user_id": user_id}).sort("created_at", -1).limit(2))
        pair = list(reversed(latest)) if len(latest) == 2 else None
    if pair is None:
        return json.dumps({"reasons": [], "a": None, "b": None}), 200
    older, newer = pair
    changes = list(get_db()[CHANGES].find({"user_id": user_id,
                                           "at": {"$gt": older["created_at"], "$lte": newer["created_at"]}}))
    return json.dumps({"a": older["_id"], "b": newer["_id"], "reasons": explain(older, newer, changes)},
                      default=custom_json_util), 200


@bp.route("/users/<user_id>/reports/<report_id>", methods=["GET"])
@returns_json
@token_required
def get_report_snapshot(user_id, report_id):
    doc = report_store.get_snapshot(get_db(), user_id, report_id)
    if doc is None:
        return error(404, "Report not found.", code="NOT_FOUND")
    return json.dumps(doc, default=custom_json_util), 200
