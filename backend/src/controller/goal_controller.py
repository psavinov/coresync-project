from analytics import track
from util import reminder_schedule
from util import reminder_skips
import json

from flask import Blueprint, g

from db.connection import get_db
from db.model.goal import Goal, GoalUpdate
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from webhooks import service as webhooks
from util.archive import ACTIVE, archive_goal, list_query, restore_group
from util.time_util import utcnow
from util.concurrency import after_update, etag, guarded_update
from util.change_log import record_changes, record_lifecycle
from suggestions.links import template_problem
from util.pagination import everything, legacy_request, paginate, wants_all
from util.http import body_id, create_body, error, json_body, not_found
from util.json_util import custom_json_util
from util.idempotency import idempotent

LIST_ORDER = [("create_date", 1)]   # I-15.04: oldest first; `_id` breaks ties
bp = Blueprint("goal", __name__)


@bp.route("/users/<user_id>/goals", methods=["POST"])
@returns_json
@token_required
@idempotent                                  # I-15.05
def create_goal(user_id):
    goal_json = create_body(user_id)

    # BE-14: referenced value / parent goal must belong to this user.
    # I-04.05: nothing new goes under an archived value or goal.
    value_id, problem = body_id(goal_json, "value_id")   # B-027: ids are plain strings before any query
    if not problem:
        parent_id, problem = body_id(goal_json, "parent_goal_id", required=False)
    if problem:
        return problem
    if not get_db().values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE}):
        return not_found("Value")
    if parent_id:
        parent = get_db().goals.find_one({"_id": parent_id, "user_id": user_id, **ACTIVE})
        if not parent:
            return not_found("Parent goal")
        if parent["value_id"] != goal_json["value_id"]:
            return error(400, "A child goal must belong to the same value as its parent.", code="PARENT_VALUE_MISMATCH")

    goal = Goal(**goal_json)
    problem = template_problem(get_db(), "goal", goal.template_id)   # I-03.05
    if problem:
        return problem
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
    if "reached" in update:
        update["reached_at"] = utcnow() if update["reached"] else None   # I-04.09
    was_achieved = None
    if update.get("achieved") is True:
        before = get_db().goals.find_one({"_id": goal_id, "user_id": user_id}, {"achieved": 1})
        was_achieved = bool(before and before.get("achieved"))
    before, problem = guarded_update(get_db().goals, {"_id": goal_id, "user_id": user_id}, update, "Goal")
    if problem:                                                          # 404, or 412 on If-Match (I-15.06)
        return problem
    record_changes(get_db(), user_id, "goal", goal_id, before, update)   # I-02.23
    updated_goal = after_update(before, update)

    if update_children and "achieved" in update:
        cascade_achieved(user_id, goal_id, update["achieved"], update["last_modified_date"])
    if was_achieved is False:
        track("goal_achieved", {"goal_id": goal_id, "value_id": updated_goal["value_id"]}, user_id=user_id)
        webhooks.emit(get_db(), user_id, "goal.achieved",                    # I-15.13: once per goal
                      {"goal_id": goal_id, "value_id": updated_goal["value_id"], "title": updated_goal.get("title")},
                      natural_key=goal_id)

    return Goal(**updated_goal).to_json(), 200, {"ETag": etag(updated_goal)}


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
                {"$set": {"achieved": achieved, "last_modified_date": modified}, "$inc": {"version": 1}})   # I-15.06


@bp.route("/users/<user_id>/goals/<goal_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_goal(user_id, goal_id):
    if get_db().goals.count_documents({"parent_goal_id": goal_id, "user_id": user_id}) > 0:
        return error(400, "Unable to delete goal which has associated children goals.", code="GOAL_HAS_SUB_GOALS")

    removed = get_db().goals.find_one_and_delete({"_id": goal_id, "user_id": user_id})
    if removed is None:
        return not_found("Goal")
    record_lifecycle(get_db(), user_id, "goal", goal_id, "deleted")

    # BE-14: no orphaned actions/notifications.
    action_ids = [a["_id"] for a in get_db().actions.find({"goal_id": goal_id, "user_id": user_id}, {"_id": 1})]
    if action_ids:
        reminder_skips.delete_many(get_db(), {"action_id": {"$in": action_ids}, "user_id": user_id})
        reminder_schedule.remove_actions(get_db(), action_ids)
        get_db().actions.delete_many({"_id": {"$in": action_ids}})

    return Goal(**removed).to_json()


@bp.route("/users/<user_id>/goals", methods=["GET"])
@returns_json
@token_required
def get_goals(user_id):
    query = list_query(user_id)  # archived ones only with ?archived=true
    if legacy_request():                                  # I-15.01 old path: the pre-v1 array
        return json.dumps(list(get_db().goals.find(query)), default=custom_json_util)
    page = everything(get_db().goals, query, LIST_ORDER) if wants_all() else paginate(get_db().goals, query, LIST_ORDER)   # I-15.04
    return json.dumps(page, default=custom_json_util)


@bp.route("/users/<user_id>/goals/<goal_id>/archive", methods=["POST"])
@returns_json
@token_required
def archive_goal_route(user_id, goal_id):
    """Archive a goal with its child goals and their actions (I-04.05); idempotent. Purged after 30 days."""
    goal = get_db().goals.find_one({"_id": goal_id, "user_id": user_id})
    if goal is None:
        return not_found("Goal")
    if goal.get("archived_at") is None:
        archive_goal(get_db(), user_id, goal_id)
        record_lifecycle(get_db(), user_id, "goal", goal_id, "archived")
        reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(g.current_user))   # I-08.11
    return Goal(**get_db().goals.find_one({"_id": goal_id})).to_json()


@bp.route("/users/<user_id>/goals/<goal_id>/restore", methods=["POST"])
@returns_json
@token_required
def restore_goal_route(user_id, goal_id):
    """Undo an archive (I-04.05). A goal archived together with its value or parent comes back with that one."""
    db = get_db()
    goal = db.goals.find_one({"_id": goal_id, "user_id": user_id})
    if goal is None:
        return not_found("Goal")
    if goal.get("archived_at") is not None:
        group = goal.get("archive_group") or goal_id
        if group != goal_id:
            return error(409, "This goal was archived with its value or parent goal; restore that instead.", code="RESTORE_PARENT_FIRST")
        if not db.values.find_one({"_id": goal["value_id"], "user_id": user_id, **ACTIVE}):
            return error(409, "Restore this goal's value first.", code="RESTORE_PARENT_FIRST")
        parent_id = goal.get("parent_goal_id")
        if parent_id and not db.goals.find_one({"_id": parent_id, "user_id": user_id, **ACTIVE}):
            return error(409, "Restore the parent goal first.", code="RESTORE_PARENT_FIRST")
        restore_group(db, user_id, goal_id)
        record_lifecycle(db, user_id, "goal", goal_id, "restored")
        reminder_schedule.resync_user(db, user_id, reminder_schedule.user_timezone(g.current_user))   # I-08.11
    return Goal(**db.goals.find_one({"_id": goal_id})).to_json()
