from analytics import track
import json
from db.connection import get_db
from util.json_util import custom_json_util
from util.archive import ACTIVE
from report import rules
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from flask import Blueprint, g

from util.time_util import local_now, resolve_timezone

bp = Blueprint("report", __name__)

@bp.route("/users/<user_id>/report", methods=["GET"])
@returns_json
@token_required
def generate_report(user_id):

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
