"""Own profile (I-05.04, plans/05 §5.5): `GET /users/<id>/profile` · `PATCH /users/<id>/profile`.

PATCH takes any subset of the editable fields (nested `social` / `notify` objects merge); the merged document is
validated as a whole by the Profile model (lengths, enums, reserved handles, discoverable needs consent).
A handle change other than letter case is allowed once per HANDLE_CHANGE_DAYS; a taken handle is 409 HANDLE_TAKEN.
Responses are `self_view` (db/serializers.py).
"""
import datetime as dt
import json

from flask import Blueprint, g, request
from pymongo.errors import DuplicateKeyError

from db.connection import get_db
from db.model.profile import Profile, ProfilePatch
from db.serializers import anonymous_card, self_view
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.profiles import ensure_profile
from util.rate_limit import rate_limit
from util.time_util import utcnow
from places import display_name
from social.aliases import alias_key, discoverable_city_counts, render_alias
from social.matching import purge_user
from social.content_filter import check_text
from social.eligibility import social_eligibility
from suggestions.repository import resolve_lang
from util.age import MIN_SOCIAL_AGE, may_use_social


bp = Blueprint("profile", __name__)

HANDLE_CHANGE_DAYS = 30
HANDLE_TAKEN = "That handle is taken. Please choose another one."
HANDLE_TOO_SOON = "You can change your handle once every 30 days."
SOCIAL_AGE_RESTRICTED = "Community features are for people aged 18 and over."
BIO_REJECTED = "Your bio can't include offensive words or contact details (email, phone, links, handles)."


def _merge(base, patch):
    out = dict(base)
    for key, value in patch.items():
        out[key] = _merge(base.get(key) or {}, value) if isinstance(value, dict) else value
    return out


def _load(user_id):
    user = get_db().users.find_one({"_id": user_id})
    if user is None:
        return None
    return ensure_profile(get_db(), user)[0]


def _respond(profile):
    return json.dumps(self_view(profile), default=custom_json_util), 200


@bp.route("/users/<user_id>/profile", methods=["GET"])
@returns_json
@token_required
def get_profile(user_id):
    profile = _load(user_id)
    return _respond(profile) if profile else not_found("User")


@bp.route("/users/<user_id>/profile", methods=["PATCH"])
@rate_limit(30, 60, "profile_update")
@returns_json
@token_required
def update_profile(user_id):
    patch = ProfilePatch(**json_body()).model_dump(exclude_unset=True)
    if "bio" in patch:                             # B-044: shown to strangers on the card, so it meets invite rules
        patch["bio"] = (patch["bio"] or "").strip() or None
        verdict = check_text(patch["bio"], kind="invite") if patch["bio"] else None
        if verdict and verdict.action == "block":
            return error(400, BIO_REJECTED, code="VALIDATION_ERROR",
                         fields=[{"field": "bio", "rule": "content", "params": {"reasons": list(verdict.reasons)}}])
    current = _load(user_id)
    if current is None:
        return not_found("User")
    now = utcnow()
    merged = _merge({k: v for k, v in current.items() if k != "handle_lc"}, patch)
    handle_changed = "handle" in patch and patch["handle"].lower() != current["handle_lc"]
    if handle_changed:
        last = current.get("handle_changed_at")
        if last and now - last < dt.timedelta(days=HANDLE_CHANGE_DAYS):
            retry = (last + dt.timedelta(days=HANDLE_CHANGE_DAYS)).isoformat(timespec="seconds")
            return error(429, HANDLE_TOO_SOON, code="HANDLE_CHANGE_TOO_SOON", retry_after=retry)
        if get_db().profiles.find_one({"handle_lc": patch["handle"].lower(), "_id": {"$ne": user_id}}, {"_id": 1}):
            return error(409, HANDLE_TAKEN, code="HANDLE_TAKEN")
        merged["handle_changed_at"] = now
    if patch.get("city_id"):                       # I-05.15: a GeoNames city from `places`; it decides the country
        place = get_db().places.find_one({"_id": patch["city_id"]}, {"country": 1})
        if place is None:
            return error(400, "Pick a city from the list.", code="VALIDATION_ERROR",
                         fields=[{"field": "city_id", "rule": "exists"}])
        merged["country"] = place["country"]
    merged["updated_at"] = now
    doc = Profile(**merged).to_bson()            # validates first (e.g. discoverable needs matching consent)
    if doc["social"]["discoverable"] and not may_use_social(        # I-13.11: social features are 18+
            get_db().users.find_one({"_id": user_id}, {"date_of_birth": 1}), now.date()):
        return error(403, SOCIAL_AGE_RESTRICTED, code="SOCIAL_AGE_RESTRICTED", params={"min_age": MIN_SOCIAL_AGE})
    if doc["social"]["discoverable"] and not current.get("social", {}).get("discoverable"):
        verdict = social_eligibility(get_db(), user_id, now, profile=doc)       # I-06.04: opt-in needs every check
        if not verdict.eligible:
            first = verdict.reasons[0]
            return error(403, first["message"], code=first["code"], params=first["params"], reasons=verdict.reasons)
    try:
        get_db().profiles.replace_one({"_id": user_id}, doc)
    except DuplicateKeyError:                       # lost a race for the same handle
        return error(409, HANDLE_TAKEN, code="HANDLE_TAKEN")
    if current.get("social", {}).get("discoverable") and not doc["social"]["discoverable"]:
        purge_user(get_db(), user_id)              # I-06.08: opting out leaves every list at once
    return _respond(doc)


@bp.route("/users/<user_id>/social/eligibility", methods=["GET"])
@rate_limit(60, 60, "social_eligibility")
@returns_json
@token_required
def get_social_eligibility(user_id):
    """What the user still needs before social features open (I-06.04): `{eligible, reasons: [{code, message, params}]}`."""
    return json.dumps(social_eligibility(get_db(), user_id).to_json())


@bp.route("/users/<user_id>/profile/preview", methods=["POST"])
@rate_limit(120, 60, "profile_preview")
@returns_json
@token_required
def preview_card(user_id):
    """How others see you (I-05.17): the anonymous card for the profile with an unsaved draft applied (same body as
    PATCH /profile), built by the same serializer and k-anonymity rule the suggestions use. Nothing is stored.
    `{card, alias, labels: {top_values: {key: title}, city}, city_generalised}`."""
    draft = request.get_json(silent=True) or {}                  # no body: the saved profile as it is
    patch = ProfilePatch(**(draft if isinstance(draft, dict) else {})).model_dump(exclude_unset=True)
    current = _load(user_id)
    if current is None:
        return not_found("User")
    merged = _merge({k: v for k, v in current.items() if k != "handle_lc"}, patch)
    if patch.get("city_id"):
        place = get_db().places.find_one({"_id": patch["city_id"]}, {"country": 1})
        if place:
            merged["country"] = place["country"]
    profile = Profile(**merged).to_bson()
    profile["derived"] = current.get("derived") or {}
    counts = discoverable_city_counts(get_db(), [profile.get("city_id")])
    if profile.get("city_id") and not current.get("social", {}).get("discoverable"):
        counts[profile["city_id"]] = counts.get(profile["city_id"], 0) + 1      # you'd count once you're visible
    card = anonymous_card(profile, "preview", city_counts=counts)
    lang = resolve_lang((g.current_user or {}).get("language"))
    titles = {}
    keys = card.get("top_values") or []
    for doc in get_db().value_templates.find({"_id": {"$in": keys}}, {"i18n": 1}):
        i18n = doc.get("i18n") or {}
        titles[doc["_id"]] = (i18n.get(lang) or {}).get("title") or (i18n.get("en") or {}).get("title") or doc["_id"]
    city = None
    if card.get("city_id"):
        place = get_db().places.find_one({"_id": card["city_id"]}, {"name": 1, "names": 1})
        city = display_name(place, lang) if place else None
    return json.dumps({
        "card": card,
        "alias": render_alias(alias_key("preview", user_id), lang),
        "labels": {"top_values": {k: titles.get(k, k) for k in keys}, "city": city},
        "city_generalised": bool(profile.get("city_id") and _show_city(profile) and not card.get("city_id")),
    }, default=custom_json_util)


def _show_city(profile):
    return bool(((profile.get("social") or {}).get("show") or {}).get("city"))
