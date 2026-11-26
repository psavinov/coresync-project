import json
import logging

from flask import Blueprint, g

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.date_util import is_action_due
from util.json_util import custom_json_util
from util.archive import ACTIVE
from util.time_util import local_now, resolve_timezone, utcnow

log = logging.getLogger(__name__)

bp = Blueprint("notification", __name__)


@bp.route("/users/<user_id>/notifications", methods=["GET"])
@returns_json
@token_required
def get_notifications(user_id):
    """Actions due today in the user's timezone, minus ones paused/stopped (BE-10)."""
    today = local_now(resolve_timezone(g.current_user)).date()

    # Skips only count until they expire (the TTL index removes them later on its own schedule).
    skipped = {n["action_id"] for n in get_db().notifications.find(
        {"user_id": user_id, "expire_at": {"$gte": utcnow()}}, {"action_id": 1})}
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

    return json.dumps(due, default=custom_json_util), 200
