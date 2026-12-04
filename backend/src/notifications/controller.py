"""Inbox REST API (I-08.04, plans/08 §8.4).

    GET  /users/<id>/inbox?cursor=&limit=&unread=true          newest first: {items, next_cursor} (I-15.04; the
                                                               cursor is the last id; `before` / `next_before`
                                                               are the older names, still accepted and sent)
    GET  /users/<id>/inbox/unread-count                        badge value / polling fallback
    POST /users/<id>/inbox/<nid>/read                          publishes notification.read
    POST /users/<id>/inbox/read-all                            publishes notification.read_all
"""
import json
import re

from flask import Blueprint, request

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from notifications import repository
from notifications.service import public, publish_control
from util.http import error

bp = Blueprint("inbox", __name__)
ULID = re.compile(r"^[0-9A-HJKMNP-TV-Z]{26}$")


@bp.route("/users/<user_id>/inbox", methods=["GET"])
@returns_json
@token_required
def list_inbox(user_id):
    try:
        limit = int(request.args.get("limit", repository.PAGE_LIMIT))
    except ValueError:
        limit = repository.PAGE_LIMIT
    unread = request.args.get("unread", "").lower() in ("1", "true", "yes")
    cursor = request.args.get("cursor") or request.args.get("before") or None
    if cursor is not None and not ULID.match(cursor):
        return error(400, "Invalid cursor.", code="INVALID_CURSOR", fields=[{"field": "cursor", "rule": "format"}])
    docs = repository.page(get_db(), user_id, cursor, limit, unread)
    following = docs[-1]["_id"] if len(docs) == max(1, min(limit, repository.MAX_PAGE_LIMIT)) else None
    return json.dumps({"items": [public(d) for d in docs], "next_cursor": following, "next_before": following})


@bp.route("/users/<user_id>/inbox/unread-count", methods=["GET"])
@returns_json
@token_required
def inbox_unread_count(user_id):
    return json.dumps({"unread": repository.unread_count(get_db(), user_id)})


@bp.route("/users/<user_id>/inbox/<notification_id>/read", methods=["POST"])
@returns_json
@token_required
def read_notification(user_id, notification_id):
    doc = repository.mark_read(get_db(), user_id, notification_id)
    if doc is None:
        return error(404, "Notification not found.", code="NOT_FOUND")
    unread = repository.unread_count(get_db(), user_id)
    publish_control(user_id, "notification.read", {"id": notification_id, "unread": unread})   # other tabs/devices
    return json.dumps({**public(doc), "unread": unread})


@bp.route("/users/<user_id>/inbox/read-all", methods=["POST"])
@returns_json
@token_required
def read_all_notifications(user_id):
    count = repository.mark_all_read(get_db(), user_id)
    publish_control(user_id, "notification.read_all", {"unread": 0})
    return json.dumps({"marked": count, "unread": 0})


# --- preferences (I-08.05) -----------------------------------------------------------------------------------------

@bp.route("/users/<user_id>/notification-preferences", methods=["GET"])
@returns_json
@token_required
def get_notification_preferences(user_id):
    from notifications import preferences
    return json.dumps(preferences.get(get_db(), user_id))


@bp.route("/users/<user_id>/notification-preferences", methods=["PATCH"])
@returns_json
@token_required
def update_notification_preferences(user_id):
    from notifications import preferences
    from util.http import json_body
    result = preferences.update(get_db(), user_id, json_body())
    from notifications import morning
    morning.sync_user(get_db(), user_id)            # I-08.21: schedule (or drop) the morning summary
    return json.dumps(result)
