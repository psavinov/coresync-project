from analytics import track
import json
from db.connection import get_db
from util.json_util import custom_json_util
from report import rules
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from flask import Blueprint, g, request

import datetime as dt
from report import engine, insights as report_insights, recap, rhythm, whatif
from report import store as report_store
from report.retention import VISIBLE
from util.rate_limit import rate_limit
from rbac.decorators import require_enabled, requires_feature
from util import insight_dismissals
from util.pagination import legacy_request, paginate
from util.http import error
from util.time_util import utcnow
from util.archive import ACTIVE

from util.time_util import local_now, resolve_timezone
from util.idempotency import idempotent

bp = Blueprint("report", __name__)

@bp.route("/users/<user_id>/report", methods=["GET"])
@returns_json
@token_required
@requires_feature("reports.enabled")                  # I-07.14
def generate_report(user_id):
    """The v2 report (I-02.08); the legacy `?v=1` payload went with the old report dialog (I-02.25)."""
    return report_v2(user_id)


def report_v2(user_id):
    db = get_db()
    today = local_now(resolve_timezone(g.current_user)).date()
    values, goals, actions, logs = report_store.load_inputs(db, user_id, today, days=rhythm.WEEK * rules.RHYTHM_WEEKS)

    metrics = engine.compute(values, goals, actions, logs, today)
    found = report_insights.without_dismissed(report_insights.build(values, goals, actions, logs, today),
                                              insight_dismissals.active(db, user_id))   # I-02.16
    track("report_generated", {"trigger": "manual", "insights": len(found["problems"])}, user_id=user_id)
    inputs = metrics.pop("inputs")
    return json.dumps({
        "algorithm_version": metrics.pop("algorithm_version"),
        "metrics": metrics,
        "insights": found,
        "rhythm": rhythm.build(actions, logs, today),       # RP-03
        "moves": whatif.moves(whatif.Base(values, goals, actions, logs, today)),   # RP-04
        "inputs_summary": {"today": inputs["today"], "follow_through": inputs["follow_through"],
                           "counts": {"values": len(values), "goals": len(goals), "actions": len(actions),
                                      "logs": len(logs)},
                           "rules": inputs["rules"]},
    }, default=custom_json_util), 200


def _flag_on(key):
    """RI-002: rollout flags for the new report features. A flag that doesn't exist counts as on (same as the
    SPA's fallback), so only an explicit off hides the feature."""
    from flags.service import evaluate
    return evaluate(key, g.current_user) is not False


SIMULATE_PER_MINUTE = 60
SIMULATE_MAX_BYTES = 4096


@bp.route("/users/<user_id>/report/simulate", methods=["POST"])
@rate_limit(SIMULATE_PER_MINUTE, 60, "report_simulate")
@returns_json
@token_required
@requires_feature("reports.simulator")                # RP-04, RI-002
def simulate_report(user_id):
    """RP-04: the score if `changes` were made (at most 10: set_value_weight {value_id, weight 1–5},
    add_weekly_action {value_id}, pause_action {action_id}; only the user's own ids). Read-only: nothing is saved.
    Returns `{alignment, by_value, current}`. 404 when the `report_simulator` flag is off for the user (RI-002)."""
    if not _flag_on("report_simulator"):
        return error(404, "Not found.", code="NOT_FOUND")
    if (request.content_length or 0) > SIMULATE_MAX_BYTES:
        return error(413, "Request too large.", code="PAYLOAD_TOO_LARGE")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error(400, "Send a JSON object with `changes`.", code="VALIDATION_ERROR",
                     fields=[{"field": "changes", "rule": "required"}])
    db = get_db()
    today = local_now(resolve_timezone(g.current_user)).date()
    values, goals, actions, logs = report_store.load_inputs(db, user_id, today)
    changes, problems = whatif.validate(payload.get("changes", []), {v["_id"] for v in values},
                                        {a["_id"] for a in actions})
    if problems:
        return error(400, "Invalid change.", code="VALIDATION_ERROR", fields=problems)
    base = whatif.Base(values, goals, actions, logs, today)
    result = base.simulate(changes)
    return json.dumps({**result, "current": base.current["alignment"]}, default=custom_json_util), 200


INSIGHT_CODES = tuple(rules.SEVERITY)
DISMISS_PATH = "/users/<user_id>/insights/<code>/<entity_id>/dismiss"


@bp.route(DISMISS_PATH, methods=["PUT"])
@returns_json
@token_required
def dismiss_insight(user_id, code, entity_id):
    """Hide one insight entity (or `_` = the whole insight) until `until` (ISO time; default 30 days, max a year)."""
    if code not in INSIGHT_CODES:
        return error(404, "Unknown insight.", code="NOT_FOUND")
    body = request.get_json(silent=True) or {}
    until = None
    if body.get("until"):
        try:
            until = dt.datetime.fromisoformat(str(body["until"]).replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return error(400, "`until` must be an ISO date-time.", code="INVALID_DATE", params={"field": "until"})
        if until <= utcnow():
            return error(400, "`until` must be in the future.", code="INVALID_DATE", params={"field": "until"})
    until = insight_dismissals.dismiss(get_db(), user_id, code, entity_id, until)
    return json.dumps({"code": code, "entity_id": entity_id, "until": until}, default=custom_json_util), 200


@bp.route(DISMISS_PATH, methods=["DELETE"])
@returns_json
@token_required
def restore_insight(user_id, code, entity_id):
    insight_dismissals.restore(get_db(), user_id, code, entity_id)
    return json.dumps({"code": code, "entity_id": entity_id, "restored": True}), 200


# --- snapshots (I-02.17) ------------------------------------------------------------------------------------------

SNAPSHOTS_PER_DAY = 5
REVIEW_FOCUS_MAX = 3
DAY_SECONDS = 86400

@bp.route("/users/<user_id>/reports", methods=["POST"])
@rate_limit(SNAPSHOTS_PER_DAY, DAY_SECONDS, "report_snapshot")
@returns_json
@token_required
@requires_feature("reports.enabled")
@idempotent                                  # I-15.05
def create_report_snapshot(user_id):
    """A manual snapshot, or `{"trigger": "review", "focus_goal_ids": [...]}` when the weekly review is finished
    (I-02.22): up to 3 of the user's own open goals picked as next week's focus are stored with it."""
    payload = request.get_json(silent=True) or {}
    trigger = payload.get("trigger", "manual")
    if trigger not in ("manual", "review"):
        return error(400, "`trigger` must be manual or review.", code="VALIDATION_ERROR",
                     fields=[{"field": "trigger", "rule": "one_of", "params": {"values": ["manual", "review"]}}])
    extra = None
    if trigger == "review":
        focus = payload.get("focus_goal_ids") or []
        if not isinstance(focus, list) or len(focus) > REVIEW_FOCUS_MAX or not all(isinstance(i, str) for i in focus):
            return error(400, f"Pick at most {REVIEW_FOCUS_MAX} goals.", code="VALIDATION_ERROR",
                         fields=[{"field": "focus_goal_ids", "rule": "max_items", "params": {"max": REVIEW_FOCUS_MAX}}])
        owned = {d["_id"] for d in get_db().goals.find({"_id": {"$in": focus}, "user_id": user_id, **ACTIVE}, {"_id": 1})}
        if set(focus) - owned:
            return error(404, "Goal not found.", code="NOT_FOUND")
        extra = {"review": {"focus_goal_ids": list(dict.fromkeys(focus))}}
    today = local_now(resolve_timezone(g.current_user)).date()
    doc = report_store.create_snapshot(get_db(), user_id, today, trigger, extra=extra)
    if trigger == "review":
        track("report_generated", {"trigger": "review", "insights": len(doc["insights"]["problems"])}, user_id=user_id)
    return json.dumps(report_store.summary(doc), default=custom_json_util), 201


@bp.route("/users/<user_id>/reports", methods=["GET"])
@returns_json
@token_required
def list_report_snapshots(user_id):
    before = None
    if request.args.get("before"):
        try:
            before = dt.datetime.fromisoformat(request.args["before"].replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return error(400, "`before` must be an ISO date-time.", code="INVALID_DATE", params={"field": "before"})
    try:
        limit = int(request.args.get("limit", report_store.LIST_LIMIT))
    except ValueError:
        limit = report_store.LIST_LIMIT
    if legacy_request():                                  # I-15.01 old path: the pre-v1 array
        return json.dumps(report_store.list_snapshots(get_db(), user_id, limit, before), default=custom_json_util), 200
    query = {"user_id": user_id, **VISIBLE, **({"created_at": {"$lt": before}} if before else {})}
    page = paginate(get_db().reports, query, [("created_at", -1)], projection=report_store.LIST_PROJECTION,
                    limit=max(1, min(limit, report_store.MAX_LIST_LIMIT)), transform=report_store.summary)  # I-15.04
    return json.dumps(page, default=custom_json_util), 200


def _pair(user_id, a_id, b_id):
    docs = [get_db().reports.find_one({"_id": rid, "user_id": user_id, **VISIBLE}) for rid in (a_id, b_id)]
    if None in docs:
        return None
    return sorted(docs, key=lambda d: d["created_at"])


@bp.route("/users/<user_id>/reports/compare", methods=["GET"])
@returns_json
@token_required
@requires_feature("reports.compare")                  # I-07.14: paid tiers
def compare_report_snapshots(user_id):
    """I-02.19: diff of two snapshots (older first, whatever the order of `a` and `b`)."""
    from report.compare import diff
    pair = _pair(user_id, request.args.get("a"), request.args.get("b"))
    if pair is None:
        return error(404, "Report not found.", code="NOT_FOUND")
    return json.dumps(diff(*pair), default=custom_json_util), 200


@bp.route("/users/<user_id>/reports/why", methods=["GET"])
@returns_json
@token_required
def explain_score_change(user_id):
    """I-02.24: why the score changed between the latest two snapshots (or `?a=&b=`): `reasons`, and (RP-02) the
    `alignment` from → to with `by_value` {title, points {from, to, delta}, weight {from, to}, events}: the per-value
    point deltas add up to the score change."""
    from report.compare import explain
    from util.change_log import COLLECTION as CHANGES
    if request.args.get("a") and request.args.get("b"):
        require_enabled("reports.compare")               # an arbitrary pair is a comparison (I-07.14)
        pair = _pair(user_id, request.args["a"], request.args["b"])
    else:
        latest = list(get_db().reports.find({"user_id": user_id, **VISIBLE}).sort("created_at", -1).limit(2))
        pair = list(reversed(latest)) if len(latest) > 1 else None
    if pair is None:
        return json.dumps({"reasons": [], "a": None, "b": None}), 200
    older, newer = pair
    changes = list(get_db()[CHANGES].find({"user_id": user_id,
                                           "at": {"$gt": older["created_at"], "$lte": newer["created_at"]}}))
    from report.compare import diff
    d = diff(older, newer)                               # RP-02: what moved the score, per value
    moved = {vid: {k: row[k] for k in ("title", "points", "weight", "events")} for vid, row in d["by_value"].items()}
    return json.dumps({"a": older["_id"], "b": newer["_id"], "reasons": explain(older, newer, changes),
                       "same_algorithm": d["same_algorithm"], "alignment": d["alignment"], "by_value": moved}, default=custom_json_util), 200


@bp.route("/users/<user_id>/reports/<report_id>/recap", methods=["GET"])
@returns_json
@token_required
def get_report_recap(user_id, report_id):
    """RP-05: the recap cards of one saved report, built only from stored snapshots (the same cards a month later):
    `{id, created_at, trigger, cards: [{code: WEEK|MOVER|FOCUS|WINS|NEXT, params}]}`. 404 like the report itself,
    and when the `report_recap` flag is off for the user (RI-002)."""
    if not _flag_on("report_recap"):
        return error(404, "Not found.", code="NOT_FOUND")
    context = report_store.recap_context(get_db(), user_id, report_id)
    if context is None:
        return error(404, "Report not found.", code="NOT_FOUND")
    snapshot, previous, history, focus_from = context
    return json.dumps({"id": snapshot["_id"], "created_at": snapshot["created_at"], "trigger": snapshot["trigger"],
                       "cards": recap.build(snapshot, previous, history, focus_from)}, default=custom_json_util), 200


@bp.route("/users/<user_id>/focus", methods=["GET"])
@returns_json
@token_required
def get_focus_goals(user_id):
    """RP-05: this week's focus: the goals picked at the latest weekly review (within 14 days) that still exist:
    `{since, goals: [{_id, title, value_id, achieved}]}` (`since` null and `goals` empty when there's none).
    404 when the `report_recap` flag is off for the user (RI-002)."""
    if not _flag_on("report_recap"):
        return error(404, "Not found.", code="NOT_FOUND")
    db = get_db()
    since, ids = report_store.latest_focus(db, user_id, utcnow() - dt.timedelta(days=rules.FOCUS_MAX_AGE_DAYS))
    found = {goal["_id"]: goal for goal in db.goals.find({"user_id": user_id, "_id": {"$in": ids}, **ACTIVE},
                                                         {"title": 1, "value_id": 1, "achieved": 1})}
    goals = [{"_id": gid, "title": found[gid].get("title"), "value_id": found[gid].get("value_id"),
              "achieved": bool(found[gid].get("achieved"))} for gid in ids if gid in found]
    return json.dumps({"since": since if goals else None, "goals": goals}, default=custom_json_util), 200


@bp.route("/users/<user_id>/reports/<report_id>", methods=["GET"])
@returns_json
@token_required
def get_report_snapshot(user_id, report_id):
    """One saved report for its page (RP-01): metrics and insights as stored, `values` and `goals` with the names the
    snapshot knew, and `previous` / `next` ({id, created_at, trigger, alignment} or null). 404 when it's hidden by
    the plan's retention, deleted or someone else's."""
    doc = report_store.get_snapshot(get_db(), user_id, report_id)
    if doc is None:
        return error(404, "Report not found.", code="NOT_FOUND")
    return json.dumps(doc, default=custom_json_util), 200
