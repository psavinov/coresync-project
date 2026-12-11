"""`GET /places?q=&country=&lang=` and `GET /places/<id>?lang=` (I-05.15): city autocomplete for the profile.

Signed-in users only (the profile's city picker), rate-limited. `q` is a name prefix in any imported spelling
("mad", "Мад", "Málaga" = "malaga"), at least MIN_QUERY characters; `country` (ISO 3166-1 alpha-2) narrows it;
`lang` picks the display name (default: the account language). Answers
`{"items": [{"id", "name", "country", "admin1", "population"}]}`, most populous first. With no GeoNames import at all
it answers 503 `PLACES_NOT_IMPORTED` instead of an empty list, so the picker says search is unavailable rather than
"No matching city" (B-040).
"""
import json
import logging
import re

from flask import Blueprint, g, request

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from places import COLLECTION, LANGUAGES, MAX_QUERY, MAX_RESULTS, MIN_QUERY, display_name, normalise
from util.http import error, not_found
from util.rate_limit import rate_limit

logger = logging.getLogger(__name__)
bp = Blueprint("places", __name__)
FIELDS = {"name": 1, "names": 1, "country": 1, "admin1": 1, "population": 1}


def _lang():
    lang = (request.args.get("lang") or (g.current_user or {}).get("language") or "en").lower()[:2]
    return lang if lang in LANGUAGES else "en"


def public(place, lang):
    return {"id": place["_id"], "name": display_name(place, lang), "country": place.get("country"),
            "admin1": place.get("admin1"), "population": place.get("population", 0)}


@bp.route("/places", methods=["GET"])
@rate_limit(60, 60, "places")
@returns_json
@token_required
def search_places():
    q = normalise(request.args.get("q"))[:MAX_QUERY]
    if len(q) < MIN_QUERY:
        return error(400, f"Type at least {MIN_QUERY} characters.", code="VALIDATION_ERROR",
                     fields=[{"field": "q", "rule": "min_length", "params": {"min": MIN_QUERY}}])
    query = {"search": {"$regex": "^" + re.escape(q)}}
    country = (request.args.get("country") or "").upper()
    if country:
        if not re.fullmatch(r"[A-Z]{2}", country):
            return error(400, "`country` must be a two-letter code.", code="VALIDATION_ERROR",
                         fields=[{"field": "country", "rule": "pattern"}])
        query["country"] = country
    lang = _lang()
    places = get_db()[COLLECTION]
    items = list(places.find(query, FIELDS).sort([("population", -1), ("_id", 1)]).limit(MAX_RESULTS))
    if not items and places.estimated_document_count() == 0:     # B-040: no import, not "no match"
        logger.warning("places: the collection is empty; import GeoNames (make places / scripts/import_places.py)")
        return error(503, "City search isn't set up yet.", code="PLACES_NOT_IMPORTED")
    return json.dumps({"items": [public(p, lang) for p in items]})


@bp.route("/places/<place_id>", methods=["GET"])
@rate_limit(120, 60, "place")
@returns_json
@token_required
def get_place(place_id):
    place = get_db()[COLLECTION].find_one({"_id": place_id[:12]}, FIELDS) if place_id.isdigit() else None
    return json.dumps(public(place, _lang())) if place else not_found("Place")
