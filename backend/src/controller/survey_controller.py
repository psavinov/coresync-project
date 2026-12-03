"""NPS / CSAT micro-surveys (I-14.13, plans/14 §14.4).

Asked at the right moments, at most once per quarter, always dismissible:

* `csat` — "How useful was this weekly review?" (1–5), offered when a weekly review is finished
  (`context=weekly_review`);
* `nps` — "How likely are you to recommend CoreSync?" (0–10), offered in the app once the account is
  `TENURE_DAYS` old (`context=app`).

    GET  /users/{id}/survey?context=weekly_review|app   → {"survey": "csat"|"nps"|null, "trigger": ...}
    POST /users/{id}/survey {"survey", "trigger", "action": "shown"}          → marks the quarter as used
    POST /users/{id}/survey {"survey", "trigger", "action": "answered", "score"} / {"action": "dismissed"}

`shown` takes the quarter atomically (`users.survey.last_prompted_at`), so two tabs can't both show it; an answer or
dismissal is accepted once, within `ANSWER_WINDOW` of being shown. Answers are stored only as analytics events
(`survey_answered` / `survey_dismissed`, through `track()`: pseudonymous with consent, unattributed without), and
`metrics_daily` sums them per day (I-14.06).
"""
import datetime
import json

from flask import Blueprint, request

from analytics import track
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.time_util import utcnow

bp = Blueprint("survey", __name__)

QUARTER = datetime.timedelta(days=90)
TENURE_DAYS = 30
ANSWER_WINDOW = datetime.timedelta(days=1)
SURVEYS = {"csat": {"trigger": "weekly_review", "context": "weekly_review", "min": 1, "max": 5},
           "nps": {"trigger": "tenure", "context": "app", "min": 0, "max": 10}}


def offered(user, context, now=None):
    """The survey to show for this context, or None."""
    now = now or utcnow()
    state = user.get("survey") or {}
    last = state.get("last_prompted_at")
    if last is not None and now - last < QUARTER:
        return None
    for name, spec in SURVEYS.items():
        if spec["context"] != context:
            continue
        if name == "nps":
            created = user.get("create_date")
            if created is None or now - created < datetime.timedelta(days=TENURE_DAYS):
                return None
        return name
    return None


@bp.route("/users/<user_id>/survey", methods=["GET"])
@returns_json
@token_required
def get_survey(user_id):
    user = get_db().users.find_one({"_id": user_id}, {"survey": 1, "create_date": 1})
    name = offered(user or {}, request.args.get("context"))
    return json.dumps({"survey": name, "trigger": SURVEYS[name]["trigger"] if name else None})


@bp.route("/users/<user_id>/survey", methods=["POST"])
@returns_json
@token_required
@rate_limit(20, 60, "survey")
def post_survey(user_id):
    body = json_body()
    name, action = body.get("survey"), body.get("action")
    spec = SURVEYS.get(name)
    if spec is None or body.get("trigger") != spec["trigger"]:
        return error(400, "Unknown survey or trigger.", code="BAD_REQUEST")
    users, now = get_db().users, utcnow()

    if action == "shown":
        user = users.find_one({"_id": user_id}, {"survey": 1, "create_date": 1}) or {}
        if offered(user, spec["context"], now) != name:
            return error(409, "This survey isn't due.", code="CONFLICT")
        last = (user.get("survey") or {}).get("last_prompted_at")
        result = users.update_one({"_id": user_id, "survey.last_prompted_at": last},
                                  {"$set": {"survey": {"last_prompted_at": now, "name": name, "responded": False}}})
        if not result.modified_count:   # another tab took this quarter first
            return error(409, "This survey isn't due.", code="CONFLICT")
        return json.dumps({"ok": True})

    if action not in ("answered", "dismissed"):
        return error(400, "action must be shown, answered or dismissed.", code="BAD_REQUEST")
    score = body.get("score")
    if action == "answered" and (isinstance(score, bool) or not isinstance(score, int)
                                 or not spec["min"] <= score <= spec["max"]):
        return error(400, f"score must be {spec['min']}–{spec['max']}.", code="VALIDATION_ERROR",
                     fields=[{"field": "score", "rule": "range", "params": {"min": spec["min"], "max": spec["max"]}}])
    result = users.update_one({"_id": user_id, "survey.name": name, "survey.responded": False,
                               "survey.last_prompted_at": {"$gte": now - ANSWER_WINDOW}},
                              {"$set": {"survey.responded": True}})
    if not result.modified_count:
        return error(409, "No open survey to answer.", code="CONFLICT")
    props = {"survey": name, "trigger": spec["trigger"]}
    if action == "answered":
        track("survey_answered", {**props, "score": score}, user_id=user_id)
    else:
        track("survey_dismissed", props, user_id=user_id)
    return json.dumps({"ok": True})
