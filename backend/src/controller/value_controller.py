from analytics import track
from util import reminder_schedule
from util import reminder_skips
import json
import re

from flask import Blueprint, g

from db.connection import get_db
from db.model.value import Value, ValueUpdate
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.archive import ACTIVE, archive_value, list_query, restore_group
from util.change_log import record_changes, record_lifecycle
from util.concurrency import after_update, etag, guarded_update
from jobs.suggestions import request_value_mapping
from rbac.decorators import check_limit
from suggestions.links import template_problem
from util.pagination import everything, legacy_request, paginate, wants_all
from util.http import create_body, error, json_body, not_found
from util.json_util import custom_json_util
from util.idempotency import idempotent

bp = Blueprint("value", __name__)

DUPLICATE_TITLE = "You already have a value with the same title."


def title_taken(user_id, title, exclude_id=None):
    """Case-insensitive per-user uniqueness of value titles (BE-13)."""
    # Archived values don't count (I-04.05): the title is free again until the archived one is restored.
    query = {"user_id": user_id, "title": {"$regex": f"^{re.escape(title)}$", "$options": "i"}, **ACTIVE}
    if exclude_id:
        query["_id"] = {"$ne": exclude_id}
    return get_db().values.count_documents(query) > 0


ORDER = [("position", 1), ("weight", -1), ("title", 1)]
MAX_REORDER = 200


def active_value_count(user_id):
    """Active (not archived) values: what `values.max` counts (I-07.07)."""
    return get_db().values.count_documents({"user_id": user_id, **ACTIVE})


def next_position(user_id):
    last = get_db().values.find_one({"user_id": user_id, "position": {"$ne": None}}, {"position": 1},
                                    sort=[("position", -1)])
    return (last["position"] + 1) if last else 0


@bp.route("/users/<user_id>/values/order", methods=["PUT"])
@returns_json
@token_required
def reorder_values(user_id):
    """I-04.10: `{"ids": [value ids in the new order]}` → positions 0…n-1, identical on every device. The ids must be
    exactly the user's active values (so a stale list from another tab is refused, not half-applied)."""
    ids = json_body().get("ids")
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids) or len(ids) > MAX_REORDER \
            or len(set(ids)) != len(ids):
        return error(400, "`ids` must list each value once.", code="VALIDATION_ERROR",
                     fields=[{"field": "ids", "rule": "unique_list"}])
    active = {v["_id"] for v in get_db().values.find({"user_id": user_id, **ACTIVE}, {"_id": 1})}
    if set(ids) != active:
        return error(409, "Your values changed; reload and try again.", code="STALE_ORDER")
    for position, value_id in enumerate(ids):
        get_db().values.update_one({"_id": value_id, "user_id": user_id}, {"$set": {"position": position}})
    values = get_db().values.find({"user_id": user_id, **ACTIVE}).sort(ORDER)
    return json.dumps(list(values), default=custom_json_util)


@bp.route("/users/<user_id>/values", methods=["POST"])
@returns_json
@token_required
@idempotent                                  # I-15.05
def create_value(user_id):
    value = Value(**create_body(user_id))
    check_limit("values.max", usage=active_value_count)                   # I-07.07: 403 LIMIT_REACHED
    problem = template_problem(get_db(), "value", value.template_key)   # I-03.05
    if problem:
        return problem
    if title_taken(user_id, value.title):
        return error(400, DUPLICATE_TITLE, code="DUPLICATE_TITLE")
    value_bson = value.to_bson()
    value_bson["_id"] = value.id
    value_bson["position"] = next_position(user_id)                       # I-04.10: new values go last
    value.position = value_bson["position"]

    get_db().values.insert_one(value_bson)
    track("value_created", {"value_id": value.id, "from_template": not value.custom}, user_id=user_id)
    if not value.template_key:
        request_value_mapping(user_id, value.id)                          # I-03.18: embeddings, worker side

    return value.to_json()


@bp.route("/users/<user_id>/values/<value_id>", methods=["PATCH"])
@returns_json
@token_required
def update_value(user_id, value_id):
    update = ValueUpdate(**json_body()).to_update_bson()
    problem = template_problem(get_db(), "value", update.get("template_key"))   # I-03.05
    if problem:
        return problem
    if "title" in update and title_taken(user_id, update["title"], exclude_id=value_id):
        return error(400, DUPLICATE_TITLE, code="DUPLICATE_TITLE")
    before, problem = guarded_update(get_db().values, {"_id": value_id, "user_id": user_id}, update, "Value")
    if problem:                                                           # 404, or 412 on If-Match (I-15.06)
        return problem
    record_changes(get_db(), user_id, "value", value_id, before, update)   # I-02.23
    updated_value = after_update(before, update)
    if "title" in update and not updated_value.get("template_key"):
        request_value_mapping(user_id, value_id)                          # I-03.18

    return Value(**updated_value).to_json(), 200, {"ETag": etag(updated_value)}


@bp.route("/users/<user_id>/values/<value_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_value(user_id, value_id):
    # BE-14: only this user's goals block the delete.
    if get_db().goals.count_documents({"value_id": value_id, "user_id": user_id}) > 0:
        return error(400, "Unable to delete value which has associated goals.", code="VALUE_HAS_GOALS")

    removed = get_db().values.find_one_and_delete({"_id": value_id, "user_id": user_id})
    if removed is None:
        return not_found("Value")
    record_lifecycle(get_db(), user_id, "value", value_id, "deleted")

    action_ids = [a["_id"] for a in get_db().actions.find({"value_id": value_id, "user_id": user_id}, {"_id": 1})]
    if action_ids:
        reminder_skips.delete_many(get_db(), {"action_id": {"$in": action_ids}, "user_id": user_id})
        reminder_schedule.remove_actions(get_db(), action_ids)
        get_db().actions.delete_many({"_id": {"$in": action_ids}})

    return Value(**removed).to_json()


@bp.route("/users/<user_id>/values", methods=["GET"])
@returns_json
@token_required
def get_values(user_id):
    query = list_query(user_id)  # archived ones only with ?archived=true; I-04.10
    if legacy_request():                                  # I-15.01 old path: the pre-v1 array
        return json.dumps(list(get_db().values.find(query).sort(ORDER)), default=custom_json_util)
    page = everything(get_db().values, query, ORDER) if wants_all() else paginate(get_db().values, query, ORDER)   # I-15.04
    return json.dumps(page, default=custom_json_util)


@bp.route("/users/<user_id>/values/<value_id>/archive", methods=["POST"])
@returns_json
@token_required
def archive_value_route(user_id, value_id):
    """Archive a value with its goals and actions (I-04.05); idempotent. Purged after 30 days."""
    value = get_db().values.find_one({"_id": value_id, "user_id": user_id})
    if value is None:
        return not_found("Value")
    if value.get("archived_at") is None:
        archive_value(get_db(), user_id, value_id)
        record_lifecycle(get_db(), user_id, "value", value_id, "archived")
        reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(g.current_user))   # I-08.11
    return Value(**get_db().values.find_one({"_id": value_id})).to_json()


@bp.route("/users/<user_id>/values/<value_id>/restore", methods=["POST"])
@returns_json
@token_required
def restore_value_route(user_id, value_id):
    """Undo an archive: the value and everything archived with it come back (I-04.05)."""
    value = get_db().values.find_one({"_id": value_id, "user_id": user_id})
    if value is None:
        return not_found("Value")
    if value.get("archived_at") is not None:
        check_limit("values.max", usage=active_value_count)               # I-07.07: restoring adds an active value
        if title_taken(user_id, value["title"], exclude_id=value_id):
            return error(409, f"You already have another value called \"{value['title']}\". Rename it first.", code="DUPLICATE_TITLE")
        restore_group(get_db(), user_id, value.get("archive_group") or value_id)
        record_lifecycle(get_db(), user_id, "value", value_id, "restored")
        reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(g.current_user))   # I-08.11
    return Value(**get_db().values.find_one({"_id": value_id})).to_json()
