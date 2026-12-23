from analytics import track
from api_docs import api_doc
from util import reminder_schedule
from util import pauses, reminder_skips
import datetime
import json

from flask import Blueprint, g
from pymongo import ReturnDocument

from db.connection import get_db
from db.model.action import Action, ActionUpdate
from db.model.base import new_id
from db.model.notification import Notification, NotificationUpdate
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.archive import ACTIVE, list_query, restore_group
from util.date_util import action_minutes
from util.concurrency import after_update, etag, guarded_update
from util.change_log import record_changes, record_lifecycle
from suggestions.links import template_problem
from util.pagination import everything, legacy_request, paginate, wants_all
from util.http import PROTECTED_CREATE_FIELDS, body_id, create_body, error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import end_of_day, local_now, local_to_utc, resolve_timezone, utcnow
from util.idempotency import idempotent

LIST_ORDER = [("create_date", 1)]   # I-15.04: oldest first; `_id` breaks ties
bp = Blueprint("action", __name__)

END_OF_TIME = datetime.datetime(9999, 12, 31)


MAX_BATCH = 10   # I-03.13: "Add all 3 minimum actions"; a few more for later bulk flows (onboarding)


def _prepare_action(user_id, action_json):
    """(Action, None) for a valid create body of this user's, else (None, error response)."""
    # BE-14: the goal must be this user's; the value is always the goal's value. I-04.32: without a goal the action
    # belongs to a value of this user's directly.
    goal_id, problem = body_id(action_json, "goal_id", required=False)   # B-027
    if not problem:
        value_id, problem = body_id(action_json, "value_id", required=goal_id is None)
    if problem:
        return None, problem
    if goal_id is None:
        if not get_db().values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE}, {"_id": 1}):
            return None, not_found("Value")
    else:
        goal = get_db().goals.find_one({"_id": goal_id, "user_id": user_id, **ACTIVE})  # I-04.05
        if not goal:
            return None, not_found("Goal")
        if value_id not in (None, goal["value_id"]):
            return None, error(400, "value_id does not match the goal's value.", code="VALUE_MISMATCH")
        action_json["value_id"] = goal["value_id"]

    action = Action(**action_json)
    problem = template_problem(get_db(), "action", action.template_id)   # I-03.05
    return (None, problem) if problem else (action, None)


def _insert_actions(user_id, actions):
    docs = []
    for action in actions:
        action_bson = action.to_bson()
        action_bson["_id"] = action.id
        docs.append(action_bson)
    if docs:
        get_db().actions.insert_many(docs)
    tz = reminder_schedule.user_timezone(g.current_user)
    for action, action_bson in zip(actions, docs):
        reminder_schedule.sync_action(get_db(), action_bson, tz)   # I-08.11
        repeat = (action.repeat_rule or "none").replace("-", "") if action.repeat else "none"
        track("action_created", {"action_id": action.id, "level": action.type, "repeat": repeat,
                                 **({"goal_id": action.goal_id} if action.goal_id else {})}, user_id=user_id)


@bp.route("/users/<user_id>/actions", methods=["POST"])
@returns_json
@token_required
@idempotent                                  # I-15.05
def create_action(user_id):
    action, problem = _prepare_action(user_id, create_body(user_id))
    if problem:
        return problem
    _insert_actions(user_id, [action])
    return action.to_json()


@bp.route("/users/<user_id>/actions/batch", methods=["POST"])
@returns_json
@token_required
@idempotent                                  # I-15.05
@api_doc(request={"type": "object", "required": ["actions"], "properties": {"actions": {
             "type": "array", "minItems": 1, "maxItems": MAX_BATCH, "items": {"$ref": "#/components/schemas/ActionCreate"}}}},
         response={200: {"type": "array", "items": {"$ref": "#/components/schemas/ActionResponse"}}})
def create_actions(user_id):
    """Several actions in one request (I-03.13 bulk add): all are checked first, then all are created, or none."""
    items = json_body().get("actions")
    if not isinstance(items, list) or not items:
        return error(400, "actions must be a non-empty list.", code="BAD_REQUEST")
    if len(items) > MAX_BATCH:
        return error(400, f"At most {MAX_BATCH} actions per request.", code="BAD_REQUEST")
    actions = []
    for item in items:
        if not isinstance(item, dict):
            return error(400, "Each action must be an object.", code="BAD_REQUEST")
        body = {k: v for k, v in item.items() if k not in PROTECTED_CREATE_FIELDS}
        action, problem = _prepare_action(user_id, {**body, "user_id": user_id})
        if problem:
            return problem
        actions.append(action)
    _insert_actions(user_id, actions)
    return "[" + ",".join(action.to_json() for action in actions) + "]"


@bp.route("/users/<user_id>/actions/<action_id>/notifications", methods=["PATCH"])
@returns_json
@token_required
def update_action_notification(user_id, action_id):
    # BE-09: only the mode comes from the body; ids come from the (authorised) URL.
    mode = NotificationUpdate(**json_body()).mode
    action = get_db().actions.find_one({"_id": action_id, "user_id": user_id})
    if action is None:
        return not_found("Action")

    # BE-18: "end of today" in the user's timezone, stored as UTC.
    tz = resolve_timezone(g.current_user)
    now = utcnow()
    if mode == 2:   # I-04.30: "stop reminding" (older clients) is a pause until the user resumes the action
        reminder_skips.delete_many(get_db(), {"action_id": action_id, "user_id": user_id})
        today = local_now(tz).date()
        _save_pauses(user_id, action, pauses.started(action.get("pauses"), "action",
                                                     pauses.start_day(get_db(), action, today), None, today))
        return Notification(user_id=user_id, action_id=action_id, mode=mode, expire_at=END_OF_TIME, create_date=now,
                            last_modified_date=now).to_json()
    expire_at = local_to_utc(end_of_day(local_now(tz)), tz)

    updated_notification = reminder_skips.collection(get_db()).find_one_and_update(
        {"user_id": user_id, "action_id": action_id},
        {
            "$set": {"mode": mode, "expire_at": expire_at, "last_modified_date": now},
            "$setOnInsert": {"_id": new_id(), "create_date": now},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )

    return Notification(**updated_notification).to_json()


@bp.route("/users/<user_id>/actions/<action_id>", methods=["PATCH"])
@returns_json
@token_required
def update_action(user_id, action_id):
    update = ActionUpdate(**json_body()).to_update_bson()
    existing = get_db().actions.find_one({"_id": action_id, "user_id": user_id})
    if existing is None:
        return not_found("Action")
    Action(**{**existing, **update})  # BE-13: the resulting schedule must be valid as a whole

    before, problem = guarded_update(get_db().actions, {"_id": action_id, "user_id": user_id}, update, "Action")
    if problem:                                                              # 404, or 412 on If-Match (I-15.06)
        return problem
    record_changes(get_db(), user_id, "action", action_id, before, update)   # I-02.23
    updated_action = after_update(before, update)
    reminder_schedule.sync_action(get_db(), updated_action, reminder_schedule.user_timezone(g.current_user))

    return Action(**updated_action).to_json(), 200, {"ETag": etag(updated_action)}


def _save_pauses(user_id, action, changed):
    """Store an action's pauses and move its reminder; `(document, None)` or `(None, error response)`."""
    if changed == (action.get("pauses") or []):
        return action, None
    update = {"pauses": changed, "last_modified_date": utcnow()}
    before, problem = guarded_update(get_db().actions, {"_id": action["_id"], "user_id": user_id}, update, "Action")
    if problem:
        return None, problem
    saved = after_update(before, update)
    reminder_schedule.sync_action(get_db(), saved, reminder_schedule.user_timezone(g.current_user))
    return saved, None


def _pause_until(today):
    """(`until` of the body as a date or None, None), or (None, error response): it must be after today."""
    text = json_body().get("until")
    if text is None:
        return None, None
    try:
        until = datetime.date.fromisoformat(str(text))
    except ValueError:
        until = None
    if until is None or until <= today:
        return None, error(400, "`until` must be a day after today, like 2024-05-10.", code="VALIDATION_ERROR",
                           fields=[{"field": "until", "rule": "other", "params": {}}])
    return until, None


PAUSE_BODY = {"type": "object", "properties": {"until": {"type": ["string", "null"], "format": "date", "description":
              "The first active day again; without it the pause lasts until resumed."}}}


@bp.route("/users/<user_id>/actions/<action_id>/pause", methods=["POST"])
@returns_json
@token_required
@api_doc(request=PAUSE_BODY)
def pause_action(user_id, action_id):
    """Pause an action from today (tomorrow when today is checked in already), I-04.30: until it's resumed or up to
    `until`. Paused days are never due and never missed. Pausing again changes the end."""
    action = get_db().actions.find_one({"_id": action_id, "user_id": user_id, **ACTIVE})
    if action is None:
        return not_found("Action")
    today = local_now(resolve_timezone(g.current_user)).date()
    until, problem = _pause_until(today)
    if problem:
        return problem
    saved, problem = _save_pauses(user_id, action, pauses.started(
        action.get("pauses"), "action", pauses.start_day(get_db(), action, today), until, today))
    return problem or (Action(**saved).to_json(), 200, {"ETag": etag(saved)})


@bp.route("/users/<user_id>/actions/<action_id>/resume", methods=["POST"])
@returns_json
@token_required
def resume_action(user_id, action_id):
    """End the action's pause (also one from "Pause everything"): it's due again from today."""
    action = get_db().actions.find_one({"_id": action_id, "user_id": user_id, **ACTIVE})
    if action is None:
        return not_found("Action")
    today = local_now(resolve_timezone(g.current_user)).date()
    saved, problem = _save_pauses(user_id, action, pauses.ended(action.get("pauses"), today))
    return problem or (Action(**saved).to_json(), 200, {"ETag": etag(saved)})


ACCOUNT_PAUSE = {"type": "object", "required": ["paused"], "properties": {"paused": {"anyOf": [
    {"type": "null"}, {"type": "object", "required": ["from"], "properties": {
        "from": {"type": "string", "format": "date"}, "until": {"type": "string", "format": "date"}}}]}}}


@bp.route("/users/<user_id>/pause", methods=["POST"])
@returns_json
@token_required
@api_doc(request=PAUSE_BODY, response={200: ACCOUNT_PAUSE})
def pause_account(user_id):
    """"Pause everything" (I-04.30): all active actions, until resumed or up to `until`."""
    today = local_now(resolve_timezone(g.current_user)).date()
    until, problem = _pause_until(today)
    if problem:
        return problem
    paused = pauses.pause_everything(get_db(), g.current_user, today, until)
    reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(g.current_user))
    return json.dumps({"paused": paused})


@bp.route("/users/<user_id>/resume", methods=["POST"])
@returns_json
@token_required
@api_doc(response={200: ACCOUNT_PAUSE})
def resume_account(user_id):
    """End "Pause everything"; actions that were paused one by one stay paused."""
    pauses.resume_everything(get_db(), g.current_user, local_now(resolve_timezone(g.current_user)).date())
    reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(g.current_user))
    return json.dumps({"paused": None})


@bp.route("/users/<user_id>/actions/<action_id>/renew", methods=["POST"])
@returns_json
@token_required
def renew_action(user_id, action_id):
    """Go on with a repeating action whose last day has passed (I-04.28): it gets no end date, is due again from today,
    and the days in between count as a pause, not as missed. An action that hasn't ended is answered unchanged."""
    query = {"_id": action_id, "user_id": user_id, **ACTIVE}
    action = get_db().actions.find_one(query)
    if action is None:
        return not_found("Action")
    today = local_now(resolve_timezone(g.current_user)).date()
    last = action["end_date"].date() if action.get("repeat") and action.get("end_date") else None
    if last is None or last >= today:
        return Action(**action).to_json(), 200, {"ETag": etag(action)}
    gaps = list(action.get("pauses") or [])
    resumes = last + datetime.timedelta(days=1)
    if resumes < today:
        gaps.append({"from": resumes.isoformat(), "until": today.isoformat(), "source": "renew"})
    update = {"end_date": None, "duration_minutes": action_minutes(action), "pauses": gaps, "last_modified_date": utcnow()}
    before, problem = guarded_update(get_db().actions, query, update, "Action")
    if problem:
        return problem
    record_changes(get_db(), user_id, "action", action_id, before, {"end_date": None})
    renewed = after_update(before, update)
    reminder_schedule.sync_action(get_db(), renewed, reminder_schedule.user_timezone(g.current_user))
    return Action(**renewed).to_json(), 200, {"ETag": etag(renewed)}


@bp.route("/users/<user_id>/actions/<action_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_action(user_id, action_id):
    removed = get_db().actions.find_one_and_delete({"_id": action_id, "user_id": user_id})
    if removed is None:
        return not_found("Action")
    record_lifecycle(get_db(), user_id, "action", action_id, "deleted")
    reminder_schedule.remove_actions(get_db(), [action_id])
    reminder_skips.delete_many(get_db(), {"action_id": action_id, "user_id": user_id})

    return Action(**removed).to_json()


@bp.route("/users/<user_id>/actions", methods=["GET"])
@returns_json
@token_required
def get_actions(user_id):
    query = list_query(user_id)  # archived ones only with ?archived=true
    if legacy_request():                                  # I-15.01 old path: the pre-v1 array
        return json.dumps(list(get_db().actions.find(query)), default=custom_json_util)
    page = everything(get_db().actions, query, LIST_ORDER) if wants_all() else paginate(get_db().actions, query, LIST_ORDER)   # I-15.04
    return json.dumps(page, default=custom_json_util)


@bp.route("/users/<user_id>/actions/<action_id>/archive", methods=["POST"])
@returns_json
@token_required
def archive_action(user_id, action_id):
    """Archive one action (I-04.06: delete with Undo); idempotent. Purged after 30 days."""
    action = get_db().actions.find_one({"_id": action_id, "user_id": user_id})
    if action is None:
        return not_found("Action")
    if action.get("archived_at") is None:
        get_db().actions.update_one({"_id": action_id, "user_id": user_id},
                                    {"$set": {"archived_at": utcnow(), "archive_group": action_id}})
        record_lifecycle(get_db(), user_id, "action", action_id, "archived")
        reminder_schedule.remove_actions(get_db(), [action_id])
    return Action(**get_db().actions.find_one({"_id": action_id})).to_json()


@bp.route("/users/<user_id>/actions/<action_id>/restore", methods=["POST"])
@returns_json
@token_required
def restore_action(user_id, action_id):
    """Undo an action archive; refused while its goal (or, without one, its value) is archived."""
    action = get_db().actions.find_one({"_id": action_id, "user_id": user_id})
    if action is None:
        return not_found("Action")
    if action.get("archived_at") is not None:
        parents, parent_id, kind = ((get_db().goals, action["goal_id"], "goal") if action.get("goal_id")
                                    else (get_db().values, action["value_id"], "value"))
        if (action.get("archive_group") or action_id) != action_id or not parents.find_one(
                {"_id": parent_id, "user_id": user_id, **ACTIVE}):
            return error(409, f"This action's {kind} is archived; restore the {kind} instead.", code="RESTORE_PARENT_FIRST")
        restore_group(get_db(), user_id, action_id)
        record_lifecycle(get_db(), user_id, "action", action_id, "restored")
        reminder_schedule.sync_action(get_db(), get_db().actions.find_one({"_id": action_id}), reminder_schedule.user_timezone(g.current_user))
    return Action(**get_db().actions.find_one({"_id": action_id})).to_json()
