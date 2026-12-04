"""Own profile (I-05.04, plans/05 §5.5): `GET /users/<id>/profile` · `PATCH /users/<id>/profile`.

PATCH takes any subset of the editable fields (nested `social` / `notify` objects merge); the merged document is
validated as a whole by the Profile model (lengths, enums, reserved handles, discoverable needs consent).
A handle change other than letter case is allowed once per HANDLE_CHANGE_DAYS; a taken handle is 409 HANDLE_TAKEN.
Responses are `self_view` (db/serializers.py).
"""
import datetime as dt
import json

from flask import Blueprint
from pymongo.errors import DuplicateKeyError

from db.connection import get_db
from db.model.profile import Profile, ProfilePatch
from db.serializers import self_view
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.profiles import ensure_profile
from util.rate_limit import rate_limit
from util.time_util import utcnow
from social.eligibility import social_eligibility
from util.age import MIN_SOCIAL_AGE, may_use_social


bp = Blueprint("profile", __name__)

HANDLE_CHANGE_DAYS = 30
HANDLE_TAKEN = "That handle is taken. Please choose another one."
HANDLE_TOO_SOON = "You can change your handle once every 30 days."
SOCIAL_AGE_RESTRICTED = "Community features are for people aged 18 and over."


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
    return _respond(doc)


@bp.route("/users/<user_id>/social/eligibility", methods=["GET"])
@rate_limit(60, 60, "social_eligibility")
@returns_json
@token_required
def get_social_eligibility(user_id):
    """What the user still needs before social features open (I-06.04): `{eligible, reasons: [{code, message, params}]}`."""
    return json.dumps(social_eligibility(get_db(), user_id).to_json())
