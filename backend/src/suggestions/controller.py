"""Public suggestions catalogue (I-03.06): localized values with search, cache-friendly."""
import json

from flask import Blueprint, request

from decorator.returns_json import returns_json
from db.connection import get_db
from suggestions import repository
from suggestions.models import CATEGORIES
from util.http import error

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
