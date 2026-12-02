"""Suggestions API: the public values catalogue (I-03.06, localized, cache-friendly) and per-user goal ideas
(I-03.08) and action ideas (I-03.09)."""
import json

from flask import Blueprint, request

from decorator.returns_json import returns_json
from decorator.token_required import token_required
from db.connection import get_db
from suggestions import personal, repository
from suggestions.models import CATEGORIES
from util.archive import ACTIVE
from util.http import error, not_found

bp = Blueprint("suggestions", __name__)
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
def goal_suggestions(user_id):
    """Ready-made goal ideas for one of the user's values (I-03.08) and action ideas (I-03.09)."""
    value_id = request.args.get("value_id")
    if not value_id:
        return error(400, "value_id is required.", code="BAD_REQUEST")
    value = get_db().values.find_one({"_id": value_id, "user_id": user_id, **ACTIVE})
    if value is None:
        return not_found("Value")
    lang = _lang()
    result = personal.goal_suggestions(get_db(), user_id, value, lang, _limit(10))
    return json.dumps({"lang": lang, **result}, ensure_ascii=False)


@bp.route("/users/<user_id>/suggestions/actions", methods=["GET"])
@bp.route("/api/v1/users/<user_id>/suggestions/actions", methods=["GET"])
@returns_json
@token_required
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
