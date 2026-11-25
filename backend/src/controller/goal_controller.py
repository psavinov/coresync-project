from analytics import track
import json

from flask import Blueprint
from pymongo import ReturnDocument

from db.connection import get_db
from db.model.goal import Goal, GoalUpdate
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import create_body, error, json_body, not_found
from util.json_util import custom_json_util

bp = Blueprint("goal", __name__)


@bp.route("/users/<user_id>/goals", methods=["POST"])
@returns_json
@token_required
def create_goal(user_id):
    goal_json = create_body(user_id)

    # BE-14: referenced value / parent goal must belong to this user.
    if not get_db().values.find_one({"_id": goal_json.get("value_id"), "user_id": user_id}):
        return not_found("Value")
    parent_id = goal_json.get("parent_goal_id")
    if parent_id:
        parent = get_db().goals.find_one({"_id": parent_id, "user_id": user_id})
        if not parent:
            return not_found("Parent goal")
        if parent["value_id"] != goal_json["value_id"]:
            return error(400, "A child goal must belong to the same value as its parent.")

    goal = Goal(**goal_json)
    goal_bson = goal.to_bson()
    goal_bson["_id"] = goal.id

    get_db().goals.insert_one(goal_bson)
    track("goal_created", {"goal_id": goal.id, "value_id": goal.value_id, "has_deadline": goal.deadline is not None,
                           "from_template": False, "is_sub_goal": bool(parent_id)}, user_id=user_id)

    return goal.to_json()


@bp.route("/users/<user_id>/goals/<goal_id>", methods=["PATCH"])
@returns_json
@token_required
def update_goal(user_id, goal_id):
    goal_update_json = dict(json_body())
    update_children = bool(goal_update_json.pop("update_children", False))

    # BE-05: only fields actually sent are written; an explicit null deadline clears it.
    update = GoalUpdate(**goal_update_json).to_update_bson()
    was_achieved = None
    if update.get("achieved") is True:
        before = get_db().goals.find_one({"_id": goal_id, "user_id": user_id}, {"achieved": 1})
        was_achieved = bool(before and before.get("achieved"))
    updated_goal = get_db().goals.find_one_and_update(
        {"_id": goal_id, "user_id": user_id}, {"$set": update}, return_document=ReturnDocument.AFTER)
    if updated_goal is None:
        return not_found("Goal")

    if update_children and "achieved" in update:
        cascade_achieved(user_id, goal_id, update["achieved"], update["last_modified_date"])
    if was_achieved is False:
        track("goal_achieved", {"goal_id": goal_id, "value_id": updated_goal["value_id"]}, user_id=user_id)

    return Goal(**updated_goal).to_json()


def cascade_achieved(user_id, goal_id, achieved, modified):
    """BE-06: propagate only `achieved` to all descendants of this user's goal."""
    visited = {goal_id}
    frontier = [goal_id]
    while frontier:
        children = [g["_id"] for g in get_db().goals.find(
            {"parent_goal_id": {"$in": frontier}, "user_id": user_id}, {"_id": 1})]
        frontier = [c for c in children if c not in visited]
        visited.update(frontier)
        if frontier:
            get_db().goals.update_many(
                {"_id": {"$in": frontier}, "user_id": user_id},
                {"$set": {"achieved": achieved, "last_modified_date": modified}})


@bp.route("/users/<user_id>/goals/<goal_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_goal(user_id, goal_id):
    if get_db().goals.count_documents({"parent_goal_id": goal_id, "user_id": user_id}) > 0:
        return error(400, "Unable to delete goal which has associated children goals.")

    removed = get_db().goals.find_one_and_delete({"_id": goal_id, "user_id": user_id})
    if removed is None:
        return not_found("Goal")

    # BE-14: no orphaned actions/notifications.
    action_ids = [a["_id"] for a in get_db().actions.find({"goal_id": goal_id, "user_id": user_id}, {"_id": 1})]
    if action_ids:
        get_db().notifications.delete_many({"action_id": {"$in": action_ids}, "user_id": user_id})
        get_db().actions.delete_many({"_id": {"$in": action_ids}})

    return Goal(**removed).to_json()


@bp.route("/users/<user_id>/goals", methods=["GET"])
@returns_json
@token_required
def get_goals(user_id):
    goals = get_db().goals.find({ "user_id": user_id })

    return json.dumps(list(goals), default=custom_json_util)
