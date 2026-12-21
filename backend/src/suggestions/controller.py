"""Suggestions API: the public values catalogue (I-03.06, localized, cache-friendly) and per-user goal ideas
(I-03.08), action ideas (I-03.09) and the events that rank them (I-03.10). Custom values the catalogue barely
covers also get AI drafts (I-16.07)."""
import json

from flask import Blueprint, g, request

from decorator.returns_json import returns_json
from decorator.token_required import token_required
from db.connection import get_db
from rbac.decorators import requires_feature, uses_quota
from rbac.service import entitlements
from suggestions import events as suggestion_events, personal, repository
from suggestions.models import CATEGORIES
from util.archive import ACTIVE
from util.http import error, json_body, not_found
from util.rate_limit import rate_limit

bp = Blueprint("suggestions", __name__)
AI_FALLBACK_BELOW = 3               # I-16.07: fewer catalogue ideas than this for a custom value → ask the AI module
CACHE = {"Cache-Control": "public, max-age=3600", "Vary": "Accept-Language"}


def _lang():
    return repository.resolve_lang(request.args.get("lang") or request.headers.get("Accept-Language"))


def _cached(body, tag):
    headers = {**CACHE, "ETag": tag}
    if tag in (request.headers.get("If-None-Match") or ""):
        return "", 304, headers
    return json.dumps(body, ensure_ascii=False), 200, headers


# Both spellings: `/suggestions/...` (plans/03 §3.5) and the versioned `/api/v1/...` the deprecation Link points to.
@bp.route("/suggestions/values", methods=["GET"])
@bp.route("/api/v1/suggestions/values", methods=["GET"])
@returns_json
def list_values():
    lang = _lang()
    category = request.args.get("category") or None
    if category and category not in CATEGORIES:
        return error(400, f"Unknown category. Use one of: {', '.join(CATEGORIES)}.", code="BAD_REQUEST")
    query = (request.args.get("q") or "")[:100]
    version, items = repository.search_values(get_db(), lang, query, category)
    body = {"lang": lang, "items": [{k: v for k, v in item.items() if k != "popularity"} for item in items]}
    return _cached(body, repository.etag(version, lang, query.casefold(), category))


@bp.route("/suggestions/values/<key>", methods=["GET"])
@bp.route("/api/v1/suggestions/values/<key>", methods=["GET"])
@returns_json
def get_value(key):
    lang = _lang()
    version, docs = repository.active_templates(get_db())
    doc = next((d for d in docs if d["_id"] == key), None)
    if doc is None:
        return error(404, "Value template not found.", code="NOT_FOUND", params={"entity": "value template"})
    item = repository.localize_value(doc, lang)
    item.pop("popularity", None)
    return _cached(item, repository.etag(version, lang, key))


def _limit(default, maximum=50):
    try:
        return max(1, min(int(request.args.get("limit", default)), maximum))
    except (TypeError, ValueError):
        return default


@bp.route("/users/<user_id>/suggestions/goals", methods=["GET"])
@bp.route("/api/v1/users/<user_id>/suggestions/goals", methods=["GET"])
@returns_json
@token_required
@requires_feature("suggestions.goals")                 # I-07.14
@uses_quota("suggestions.requests_per_day")
def goal_suggestions(user_id):
    """Ready-made goal ideas for one of the user's values (I-03.08), action ideas (I-03.09) and the events that rank them (I-03.10)."""
    value_id = request.args.get("value_id")
    if not value_id:
        return error(400, "value_id is required.", code="BAD_REQUEST")
    value = get_db().values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE})
    if value is None:
        return not_found("Value")
    horizon = request.args.get("horizon") or None
    if horizon not in (None, "ongoing", "1y", "3m"):
        return error(400, "horizon must be one of: ongoing, 1y, 3m.", code="BAD_REQUEST")
    lang = _lang()
    shown = entitlements(g.current_user["_id"]).limit("suggestions.goals_shown")   # free: 5 ideas (§7.8)
    limit = _limit(10) if shown is None else min(_limit(10), shown)
    result = personal.goal_suggestions(get_db(), user_id, value, lang, limit, horizon=horizon)
    ai, ai_blocked = custom_value_drafts(value, result["items"], lang)
    return json.dumps({"lang": lang, **result, "ai": ai, "ai_blocked": ai_blocked}, ensure_ascii=False, default=str)


def custom_value_drafts(value, items, lang):
    """(AI result, None) | (None, blocking error code) | (None, None) (I-16.07, plans/16 §16.1 #2).

    Only for a custom value (no `template_key`) with fewer than AI_FALLBACK_BELOW catalogue ideas; the ideas already
    shown go along so the drafts don't repeat them. Kill switch, opt-in and the daily AI quota apply
    (`ai.access`); a block or an unavailable back-end just means no drafts: suggestions are never an error."""
    if value.get("template_key") or len(items) >= AI_FALLBACK_BELOW:
        return None, None
    from ai import access, catalogue, semantic, service
    shown = {"goals": [{k: item.get(k) for k in ("title", "min", "mid", "max")} for item in items]}
    # I-16.12: goals of the nearest templates by meaning come first (none without the API's embedder)
    nearby = catalogue.nearby_goals(get_db(), value, lang, semantic.embedder_for(g.current_user),
                                    skip=[i.get("id") for i in items] + [i.get("title") for i in items])
    if nearby:
        shown["nearby"] = nearby
    try:
        return access.run(get_db(), g.current_user, "custom_value_ideas", {"value_id": value["_id"]}, language=lang,
                          catalogue=shown), None
    except access.Blocked as exc:
        return None, json.loads(exc.response[0]).get("code")
    except service.AIUnavailable:
        return None, None


def _wizard_goal(user_id):
    """B-054: the first-run wizard's last step ("Choose your first steps") offers action ideas on every plan, but
    only for the goals that wizard created (`goal_ids` is stored when it leaves the goals step), and only while it
    is still open: finishing or skipping it ends the exception."""
    state = (g.current_user or {}).get("onboarding") or {}
    return state.get("status") == "in_progress" and request.args.get("goal_id") in (state.get("goal_ids") or [])


@bp.route("/users/<user_id>/suggestions/actions", methods=["GET"])
@bp.route("/api/v1/users/<user_id>/suggestions/actions", methods=["GET"])
@returns_json
@token_required
@requires_feature("suggestions.actions", unless=_wizard_goal)   # I-07.14: paid tiers; the setup wizard on any plan
@uses_quota("suggestions.requests_per_day")
def action_suggestions(user_id):
    """Concrete actions for one of the user's goals, the requested target level first (I-03.09)."""
    goal_id = request.args.get("goal_id")
    if not goal_id:
        return error(400, "goal_id is required.", code="BAD_REQUEST")
    level = request.args.get("level") or None
    if level not in (None, "min", "mid", "max"):
        return error(400, "level must be one of: min, mid, max.", code="BAD_REQUEST")
    goal = get_db().goals.find_one({"_id": goal_id, "user_id": user_id, **ACTIVE})
    if goal is None:
        return not_found("Goal")
    lang = _lang()
    result = personal.action_suggestions(get_db(), user_id, goal, level, lang, _limit(5))
    return json.dumps({"lang": lang, **result}, ensure_ascii=False)


@bp.route("/users/<user_id>/suggestions/events", methods=["POST"])
@bp.route("/api/v1/users/<user_id>/suggestions/events", methods=["POST"])
@rate_limit(60, 60, "suggestion_events")
@returns_json
@token_required
def record_suggestion_events(user_id):
    """Batch of shown / accepted / dismissed events (I-03.10). Unknown template ids are skipped, not errors."""
    try:
        batch = suggestion_events.parse_batch(json_body())
    except suggestion_events.EventError as exc:
        return error(400, str(exc), code="BAD_REQUEST")
    recorded, ignored = suggestion_events.record(get_db(), user_id, batch)
    return json.dumps({"recorded": recorded, "ignored": ignored})
