import json
import logging

from flask import Blueprint, g
from util import reminder_skips

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.date_util import is_action_due
from util.json_util import custom_json_util
from util.archive import ACTIVE
from util.time_util import local_now, resolve_timezone, utcnow

log = logging.getLogger(__name__)

bp = Blueprint("notification", __name__)


# I-08.06: today's due actions moved to `/actions/due-today`; `/notifications` is a deprecated alias for one
# release (the name now belongs to the inbox, plans/08).
DEPRECATION = {"Deprecation": "true", "Link": '</users/{user_id}/actions/due-today>; rel="successor-version"'}


@bp.route("/users/<user_id>/actions/due-today", methods=["GET"])
@returns_json
@token_required
def get_due_today(user_id):
    return due_today(user_id), 200


@bp.route("/users/<user_id>/notifications", methods=["GET"])
@returns_json
@token_required
def get_notifications(user_id):
    """Deprecated alias of `get_due_today` (I-08.06)."""
    headers = {**DEPRECATION, "Link": DEPRECATION["Link"].format(user_id=user_id)}
    return due_today(user_id), 200, headers


def due_today(user_id):
    """Actions due today in the user's timezone, minus ones paused/stopped (BE-10) or checked in (I-02.03)."""
    today = local_now(resolve_timezone(g.current_user)).date()

    # Skips only count until they expire (the TTL index removes them later on its own schedule).
    skipped = reminder_skips.skipped_action_ids(get_db(), user_id, utcnow())
    # I-02.03: occurrences already checked in today (done or skipped) are no longer due.
    skipped |= {log["action_id"] for log in get_db().action_logs.find(
        {"user_id": user_id, "occurrence_date": today.isoformat()}, {"action_id": 1})}

    due = []
    for action in get_db().actions.find({"user_id": user_id, **ACTIVE}):  # archived actions never remind (I-04.05)
        if action["_id"] in skipped:
            continue
        try:
            if is_action_due(action, today):
                due.append(action)
        except ValueError:
            log.warning("Skipping action %s with invalid repeat_rule %r", action["_id"], action.get("repeat_rule"))

    return json.dumps(due, default=custom_json_util)
