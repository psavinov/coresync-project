"""AI draft endpoints (plans/16). Every handler goes through `ai.access.run` (kill switch, opt-in, quota) and returns
the service's result as is: `{use_case, kind: "draft" | "resources", label: "ai_suggestion", output, …}`.

    POST /api/v1/users/<id>/ai/report-explanation   {"value_id": "...", "lang"?: "en|ru|es"}     (I-16.08)
    GET  /api/v1/users/<id>/ai/weekly-summary        → {"summary": {...} | null}                   (I-16.09)
    POST /api/v1/users/<id>/ai/goal-sharpening       {"title", "value_id", "lang"?}               (I-16.06)
    GET  /api/v1/users/<id>/ai/reschedule            → better times / weekdays (I-16.13; plan feature ai.coaching)
    GET  /api/v1/users/<id>/ai/slip-risk             → actions likely to be missed this week (I-16.14; ai.coaching)
    GET  /api/v1/users/<id>/ai/reflection            → one question about what keeps getting in the way (I-16.15)
    PUT|DELETE /api/v1/users/<id>/ai/drafts/<use_case>/<action_id>/dismiss   "not now" for 28 days / undo
    POST /api/v1/users/<id>/ai/quick-add             {"text"} → an action draft from one sentence (I-16.16; every
                                                     plan, no AI opt-in or quota: grammars, no model)

Errors: 503 `AI_DISABLED` (kill switch), 403 `AI_OPT_IN_REQUIRED`, 403 `LIMIT_REACHED` (`ai.requests_per_day`),
503 `AI_UNAVAILABLE` (no valid answer: show the report as it is), 404 for an unknown value.
"""
import datetime as dt
import json
from typing import Literal, Optional

from flask import Blueprint, g, request
from pydantic import BaseModel, ConfigDict, Field

from ai import access, service, templates
from ai.context import DISMISS_CODES
from api_docs.openapi import api_doc
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.decorators import requires_feature
from util import insight_dismissals
from util.date_util import action_minutes
from util.archive import ACTIVE
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from util.time_util import utcnow

bp = Blueprint("ai", __name__)

ERRORS = {403: {"AI_OPT_IN_REQUIRED", "LIMIT_REACHED"}, 503: {"AI_DISABLED", "AI_UNAVAILABLE"}}


def unavailable():
    return error(503, "No AI suggestion is available right now.", code="AI_UNAVAILABLE")


class SharpenRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    title: str = Field(min_length=1, max_length=200)
    value_id: str = Field(min_length=1, max_length=64, pattern=r"^[^$]")
    lang: Optional[Literal["en", "ru", "es"]] = None


FALLBACK_IDEAS = 5


class ExplainRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    value_id: str = Field(min_length=1, max_length=64, pattern=r"^[^$]")
    lang: Optional[Literal["en", "ru", "es"]] = None


def language(lang):
    """The requested language, else the user's (en/ru/es)."""
    return templates.resolve_lang(lang or g.current_user.get("language"))


def respond(use_case, request, lang, **kwargs):
    """Run one use case for the signed-in user and turn every outcome into a response."""
    try:
        result = access.run(get_db(), g.current_user, use_case, request, language=lang, **kwargs)
    except access.Blocked as exc:
        return exc.response
    except service.AIUnavailable:
        return unavailable()
    return json.dumps(result, ensure_ascii=False, default=str)


@bp.route("/users/<user_id>/ai/report-explanation", methods=["POST"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@api_doc(errors=ERRORS)
def explain_report_value(user_id):
    """Why a value has its report status, in plain language with the user's own numbers (I-16.08). A draft labelled
    `ai_suggestion`; the report itself doesn't change."""
    body = ExplainRequest.model_validate(json_body())
    if get_db().values.find_one({"_id": body.value_id, "user_id": user_id, **ACTIVE}, {"_id": 1}) is None:
        return not_found("Value")
    return respond("report_explanation", {"value_id": body.value_id}, language(body.lang))


@bp.route("/users/<user_id>/ai/weekly-summary", methods=["GET"])
@returns_json
@token_required
def weekly_summary(user_id):
    """The latest weekly AI recap (I-16.09), made by a background job after the weekly report snapshot:
    `{"summary": {report_id, week, created_at, kind, label, output: {went_well, slipped, suggestion, value_ids}} |
    null}`. Null when there is none from the last 8 days or AI suggestions are off."""
    from ai import weekly
    summary = weekly.latest(get_db(), user_id) if access.opted_in(g.current_user) else None
    return json.dumps({"summary": summary}, ensure_ascii=False, default=str)


@bp.route("/users/<user_id>/ai/goal-sharpening", methods=["POST"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@api_doc(errors={403: ERRORS[403], 503: {"AI_DISABLED"}})
def sharpen_goal(user_id):
    """Turn a vague goal title into a measurable draft: minimum / target / stretch levels and up to 3 starter actions
    (I-16.06). Synchronous with a 10 s limit. Nothing is saved: the editor shows the draft to accept, edit or dismiss.
    When no AI answer comes in time: `{kind: "fallback", items: [catalogue goal ideas]}` instead of an error."""
    from ai import catalogue
    from suggestions import personal
    body = SharpenRequest.model_validate(json_body())
    db = get_db()
    value = db.values.find_one({"_id": body.value_id, "user_id": user_id, **ACTIVE})
    if value is None:
        return not_found("Value")
    lang = language(body.lang)
    material = catalogue.for_goal_sharpening(db, user_id, body.value_id, lang, title=body.title,
                                             embedder=semantic_embedder())
    try:
        result = access.run(db, g.current_user, "goal_sharpening", {"title": body.title, "value_id": body.value_id},
                            language=lang, catalogue=material)
    except access.Blocked as exc:
        return exc.response
    except service.AIUnavailable:
        ideas = personal.goal_suggestions(db, user_id, value, lang, FALLBACK_IDEAS)["items"]
        result = {"use_case": "goal_sharpening", "kind": "fallback", "language": lang, "items": ideas}
    return json.dumps(result, ensure_ascii=False, default=str)


# --- AI coaching v2 (plans/16-ai-coach-v2.md) -------------------------------------------------------------------

COACHING_FLAG = "ai_coaching"
COACHING_ERRORS = {403: ERRORS[403] | {"FEATURE_NOT_AVAILABLE"}, 404: {"NOT_FOUND"}, 503: ERRORS[503]}
# "Not now" on a coaching draft: stored with the report insight dismissals under its own code (ai.context.DISMISS_CODES)
DISMISS_DAYS = 28


class QuickAddRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    text: str = Field(min_length=1, max_length=200)
    lang: Optional[str] = None


@bp.route("/users/<user_id>/ai/quick-add", methods=["POST"])
@rate_limit(30, 60, "quick_add")
@returns_json
@token_required
@api_doc(request=QuickAddRequest)
def quick_add(user_id):
    """An action draft from one sentence (I-16.16): `{kind: "draft", label: "suggested", output: {summary,
    repeat_rule, weekdays, times_per_week, time, start, goal_id, goal_choices, value_id, type, confidence}}`. Deterministic
    grammars (en/ru/es) and a goal pick by words and catalogue topics; nothing is saved. Every plan, no AI opt-in or
    quota, works with the AI kill switch on; 404 while the `ai_coaching` flag is off. A sentence that reads like a
    crisis gets `{kind: "resources"}`."""
    from ai import moderation, quickadd
    from analytics import track
    from util.time_util import local_now, resolve_timezone
    if not coaching_on():
        return _hidden()
    body = QuickAddRequest.model_validate(json_body())
    crisis = moderation.classify([body.text], moderation.CRISIS, embedder=semantic_embedder())
    if crisis:
        return json.dumps({"kind": "resources", "output": moderation.resources(crisis, language(body.lang))})
    db = get_db()
    today = local_now(resolve_timezone(g.current_user)).date()
    draft = quickadd.parse(body.text, today)
    if draft.times_per_week:
        draft = quickadd.parse(body.text, today, _weekday_rates(db, user_id, today))
    goals = _quick_add_goals(db, user_id)
    goal_id, choices, goal_confidence = quickadd.pick_goal(draft.summary, goals, quickadd.topics_from_db(db))
    # I-04.32: no goal fits → the value it belongs to, as an everyday action without a goal
    value_id = None if goal_id or choices else quickadd.pick_goal(
        draft.summary, [{"id": v["_id"], "title": v.get("title")} for v in
                        db.values.find({"user_id": user_id, **ACTIVE}, {"title": 1})], quickadd.topics_from_db(db))[0]
    confidence = {**draft.confidence, **({"goal_id": goal_confidence} if goal_id else {})}
    track("quick_add_drafted", {"repeat": bool(draft.repeat_rule), "time": bool(draft.time),
                                "goal": "picked" if goal_id else ("choose" if choices else "none")}, user_id=user_id)
    return json.dumps({"kind": "draft", "label": "suggested", "output": {
        "summary": draft.summary, "repeat_rule": draft.repeat_rule, "weekdays": draft.weekdays,
        "times_per_week": draft.times_per_week, "time": draft.time,
        "start": draft.start.isoformat() if draft.start else None, "goal_id": goal_id, "goal_choices": choices, "value_id": value_id,
        "type": "min", "confidence": confidence}})


def _quick_add_goals(db, user_id):
    """The user's open goals with their value's title and actions' summaries (the only user data the pick reads)."""
    values = {v["_id"]: v.get("title") for v in db.values.find({"user_id": user_id, **ACTIVE}, {"title": 1})}
    actions = {}
    for a in db.actions.find({"user_id": user_id, **ACTIVE}, {"goal_id": 1, "summary": 1}):
        actions.setdefault(a.get("goal_id"), []).append(a.get("summary"))
    return [{"id": goal["_id"], "title": goal.get("title"), "value_title": values.get(goal.get("value_id")),
             "actions": actions.get(goal["_id"], [])}
            for goal in db.goals.find({"user_id": user_id, "achieved": {"$ne": True}, **ACTIVE},
                                      {"title": 1, "value_id": 1})
            if goal.get("value_id") in values]


def _weekday_rates(db, user_id, today):
    """Done rate per weekday (rhythm, RP-03) when every weekday has enough history, else None."""
    from report import rhythm, rules, store
    values, goals, actions, logs = store.load_inputs(db, user_id, today, days=7 * 12)
    rows = rhythm.build(actions, logs, today).get("by_weekday") or []
    if len(rows) != 7 or any(r["expected"] < rules.MIN_OCCURRENCES_FOR_RANKING for r in rows):
        return None
    return [r["done"] / r["expected"] for r in rows]


def semantic_embedder():
    """The in-process embedder for meaning-based matching (I-16.12), or None (`ai.semantic.embedder_for`)."""
    from ai import semantic
    return semantic.embedder_for(g.current_user)


def coaching_on():
    """Rollout flag `ai_coaching` (a missing flag counts as on, like the SPA's fallback)."""
    from flags.service import evaluate
    return evaluate(COACHING_FLAG, g.current_user) is not False


def _hidden():
    return error(404, "Not found.", code="NOT_FOUND")


ACTION_KEYS = ("version", "start_date", "end_date", "duration_minutes", "repeat", "repeat_rule", "goal_id", "value_id", "summary")


def _with_actions(result, user_id):
    """Add the current `{version, start_date, end_date, repeat, goal_id, summary, …}` of every action a draft names, so the SPA can apply
    it with `PATCH` + If-Match without another request."""
    ids = [item.get("action_id") for item in (result.get("output") or {}).get("items") or [] if item.get("action_id")]
    docs = get_db().actions.find({"_id": {"$in": ids}, "user_id": user_id, **ACTIVE},
                                 dict.fromkeys(ACTION_KEYS, 1))
    result["actions"] = {d["_id"]: {**{k: d.get(k) for k in ACTION_KEYS}, "duration_minutes": action_minutes(d)}
                         for d in docs}
    return result


@bp.route("/users/<user_id>/ai/reschedule", methods=["GET"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@requires_feature("ai.coaching")
@api_doc(errors=COACHING_ERRORS)
def reschedule(user_id):
    """Better times for up to 2 actions, from the user's own check-ins (I-16.13): `{kind, output: {items: [{action_id,
    kind: "time" | "weekday", text, to_time, to_weekday}]}, actions: {id: {version, start_date, end_date, duration_minutes, …}}}`.
    A `time` draft is applied by the SPA (`PATCH` the action's times, If-Match); a `weekday` one is advice (moving
    a weekly action's day rewrites its past occurrences, so the user does it in the editor). Doesn't use the daily
    AI quota. 404 while the `ai_coaching` flag is off."""
    return _coaching("reschedule", user_id)


def _coaching(use_case, user_id):
    """A coaching use case for the signed-in user (no quota), with the actions its items name."""
    if not coaching_on():
        return _hidden()
    try:
        result = access.run(get_db(), g.current_user, use_case, language=language(request.args.get("lang")),
                            quota=False)
    except access.Blocked as exc:
        return exc.response
    except service.AIUnavailable:
        return unavailable()
    if result.get("kind") == "draft":
        _with_actions(result, user_id)
    return json.dumps(result, ensure_ascii=False, default=custom_json_util)


@bp.route("/users/<user_id>/ai/slip-risk", methods=["GET"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@requires_feature("ai.coaching")
@api_doc(errors=COACHING_ERRORS)
def slip_risk(user_id):
    """Up to 2 actions likely to be missed this week (I-16.14): `{kind, output: {items: [{action_id, chance_pct, text,
    remedy: "time" | "pause" | "smaller", to_time}]}, actions: {id: {version, start_date, end_date, goal_id, …}}}`.
    A `time` remedy is applied like a reschedule draft; `pause` and `smaller` open the goal. Doesn't use the daily AI
    quota. 404 while the `ai_coaching` flag is off."""
    return _coaching("slip_risk", user_id)


@bp.route("/users/<user_id>/ai/reflection", methods=["GET"])
@rate_limit(30, 60, "ai")
@returns_json
@token_required
@requires_feature("ai.coaching")
@api_doc(errors=COACHING_ERRORS)
def reflection(user_id):
    """At most one question about an action skipped or missed ≥ 2 times in 14 days with one dominant reason
    (I-16.15): `{kind, output: {items: [{action_id, theme, text, remedy: "time" | "goal" | "reminder" | "value",
    to_time, value_id}]}, actions: {…}}`. `time` is applied like a reschedule draft; `goal` and `reminder` open the
    goal, `value` the value. Never sees note text. Doesn't use the daily AI quota. 404 while `ai_coaching` is off."""
    return _coaching("reflection_prompt", user_id)


DRAFT_DISMISS_PATH = "/users/<user_id>/ai/drafts/<use_case>/<action_id>/dismiss"


def _dismiss_target(user_id, use_case, action_id):
    if use_case not in DISMISS_CODES:
        return None, _hidden()
    if get_db().actions.find_one({"_id": action_id, "user_id": user_id}, {"_id": 1}) is None:
        return None, not_found("Action")
    return DISMISS_CODES[use_case], None


@bp.route(DRAFT_DISMISS_PATH, methods=["PUT"])
@returns_json
@token_required
@api_doc(errors={404: {"NOT_FOUND"}})
def dismiss_draft(user_id, use_case, action_id):
    """"Not now" on a coaching draft for one action: it isn't suggested again for 28 days (`DELETE` undoes it)."""
    code, problem = _dismiss_target(user_id, use_case, action_id)
    if problem:
        return problem
    until = insight_dismissals.dismiss(get_db(), user_id, code, action_id,
                                       until=utcnow() + dt.timedelta(days=DISMISS_DAYS))
    return json.dumps({"use_case": use_case, "action_id": action_id, "until": until}, default=custom_json_util)


@bp.route(DRAFT_DISMISS_PATH, methods=["DELETE"])
@returns_json
@token_required
@api_doc(errors={404: {"NOT_FOUND"}})
def restore_draft(user_id, use_case, action_id):
    code, problem = _dismiss_target(user_id, use_case, action_id)
    if problem:
        return problem
    insight_dismissals.restore(get_db(), user_id, code, action_id)
    return json.dumps({"use_case": use_case, "action_id": action_id, "restored": True})
