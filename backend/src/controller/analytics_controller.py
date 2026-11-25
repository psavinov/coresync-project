"""Client analytics events, posted in batches by the SPA (plans/11 I-14.03).

    POST /api/v1/events
    {"anonymous_id": "…", "locale": "en", "theme": "dark",
     "events": [{"name": "onboarding_step_viewed", "props": {"step": "values"}}, …]}

* Only `client` events from `events.json` are accepted; server events can't be
  forged from the browser. Each event is validated on its own: valid ones are
  stored, invalid ones come back in `rejected` with a stable `code`.
  A malformed batch is a 400 with a `code`.
* The actor is the client's anonymous id (per browser session, so no stable
  identifier). A signed-in user who gave `analytics` consent sends the access
  token and is counted under their pseudonymous actor instead (I-14.05).
  No login needed.
* Timestamps are the server's: client clocks can't be trusted.
* Rate-limited per IP; at most MAX_BATCH events per request.
"""
import json
import re

from flask import Blueprint, request

from analytics.events import EVENTS, EventSchemaError, validate_event
from analytics.tracking import build_event, dispatch
from decorator.returns_json import returns_json
from util.http import error
from util.rate_limit import rate_limit

bp = Blueprint("analytics", __name__)

MAX_BATCH = 50
ANONYMOUS_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")
LOCALES = ("en", "ru", "es")
THEMES = ("light", "dark", "system")


def _batch_error(code, message):
    body, status = error(400, message)
    data = json.loads(body)
    data["code"] = code
    return json.dumps(data), status


def _event_problem(item):
    """None if valid, else a stable code."""
    if not isinstance(item, dict) or not isinstance(item.get("name"), str):
        return "event.invalid"
    spec = EVENTS.get(item["name"])
    if spec is None:
        return "event.unknown"
    if spec["source"] != "client":
        return "event.server_only"
    try:
        validate_event(item["name"], item.get("props") or {}, source="client")
    except EventSchemaError:
        return "event.invalid_props"
    return None


def _consenting_user_id():
    if not request.headers.get("Authorization"):
        return None
    from auth.tokens import AuthError, authenticate
    try:
        user = authenticate()
    except AuthError:
        return None
    return user["_id"] if user.get("analytics_consent") else None


@bp.route("/api/v1/events", methods=["POST"])
@rate_limit(60, 60, "client_events")
@returns_json
def post_events():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("events"), list):
        return _batch_error("batch.invalid", "Body must be an object with an `events` list.")
    items = body["events"]
    if not items:
        return _batch_error("batch.empty", "No events.")
    if len(items) > MAX_BATCH:
        return _batch_error("batch.too_large", f"At most {MAX_BATCH} events per request.")
    anonymous_id = body.get("anonymous_id")
    if not isinstance(anonymous_id, str) or not ANONYMOUS_ID.match(anonymous_id):
        return _batch_error("batch.anonymous_id", "A valid `anonymous_id` is required.")
    locale = body.get("locale") if body.get("locale") in LOCALES else None
    theme = body.get("theme") if body.get("theme") in THEMES else None

    user_id = _consenting_user_id()
    accepted, rejected = [], []
    for index, item in enumerate(items):
        code = _event_problem(item)
        if code:
            rejected.append({"index": index, "code": code})
            continue
        accepted.append(build_event(item["name"], item.get("props") or {}, user_id=user_id,
                                    anonymous_id=None if user_id else anonymous_id, locale=locale, theme=theme))
    if accepted:
        dispatch(accepted)
    return json.dumps({"accepted": len(accepted), "rejected": rejected}), 202
