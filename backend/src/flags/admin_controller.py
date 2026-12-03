"""Admin API for feature flags (I-14.08). Same gate as every admin endpoint (`rbac/admin.py`).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/flags` · `GET …/flags/<key>` | List / read |
| `POST …/flags` | Create (`_id`, `type`, `enabled`, `rollout`, `variants`, `default_variant`, `targeting`, `salt`, `description`) |
| `PUT …/flags/<key>` | Replace |
| `PATCH …/flags/<key>` | Change some fields, e.g. `{"enabled": false}` (kill switch) or `{"rollout": 25}` |
| `DELETE …/flags/<key>` | Remove (code then sees it as off) |
| `GET …/flags/<key>/evaluate?user_id=` | What one user gets and why (bucket, targeting) |
| `PUT /api/v1/admin/users/<id>/cohorts` | `{"cohorts": ["beta"]}`: the user's targeting cohorts |

Every change bumps `flag_settings.version` (applies on the next request in every process) and is audited
(`flag.create` / `flag.update` / `flag.delete` / `user.cohorts`).
"""
import json

from flask import Blueprint, g, request
from pydantic import BaseModel, ConfigDict, Field

from db.connection import get_db
from decorator.returns_json import returns_json
from flags import service
from flags.models import LABEL_RE, Flag
from rbac.admin import actor, admin_required, record
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import utcnow

bp = Blueprint("flags_admin", __name__)
PREFIX = "/api/v1/admin"
EDITABLE = ("description", "type", "enabled", "rollout", "variants", "default_variant", "targeting", "salt")


class CohortsBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cohorts: list[str] = Field(max_length=20)


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _snapshot(doc):
    return {k: doc.get(k) for k in EDITABLE} if doc else None


def _save(db, flag, before, action):
    doc = flag.to_bson()
    db.flags.replace_one({"_id": doc["_id"]}, doc, upsert=True)
    service.bump_version(db)
    record(db, action, "flag", doc["_id"], _snapshot(before), _snapshot(doc))
    return doc


def _editable(body):
    unknown = set(body) - set(EDITABLE) - {"_id"}
    if unknown:
        return None, error(400, f"Unknown field(s): {', '.join(sorted(unknown))}", code="VALIDATION_ERROR",
                           fields=[{"field": f, "rule": "unknown"} for f in sorted(unknown)])
    return {k: v for k, v in body.items() if k in EDITABLE}, None


@bp.route(f"{PREFIX}/flags", methods=["GET"])
@returns_json
@admin_required()
def list_flags():
    return _dump({"items": list(get_db().flags.find().sort("_id", 1))})


@bp.route(f"{PREFIX}/flags/<key>", methods=["GET"])
@returns_json
@admin_required()
def get_flag(key):
    doc = get_db().flags.find_one({"_id": key})
    return _dump(doc) if doc else not_found("Flag")


@bp.route(f"{PREFIX}/flags", methods=["POST"])
@returns_json
@admin_required()
def create_flag():
    body = json_body()
    fields, problem = _editable(body)
    if problem:
        return problem
    if not body.get("_id"):
        return error(400, "`_id` is required.", code="VALIDATION_ERROR", fields=[{"field": "_id", "rule": "required"}])
    db = get_db()
    flag = Flag(_id=body["_id"], **fields, version=1, updated_at=utcnow(), updated_by=actor(g.current_user))
    if db.flags.find_one({"_id": flag.id}, {"_id": 1}):
        return error(409, f"Flag {flag.id!r} already exists.", code="FLAG_EXISTS")
    return _dump(_save(db, flag, None, "flag.create"), 201)


def _update(key, replace):
    body = json_body()
    fields, problem = _editable(body)
    if problem:
        return problem
    if body.get("_id") not in (None, key):
        return error(400, "`_id` can't be changed.", code="VALIDATION_ERROR", fields=[{"field": "_id", "rule": "immutable"}])
    db = get_db()
    current = db.flags.find_one({"_id": key})
    if current is None:
        return not_found("Flag")
    base = {"_id": key} if replace else {k: current[k] for k in EDITABLE if k in current} | {"_id": key}
    flag = Flag(**{**base, **fields, "version": int(current.get("version") or 1) + 1, "updated_at": utcnow(),
                   "updated_by": actor(g.current_user)})
    return _dump(_save(db, flag, current, "flag.update"))


@bp.route(f"{PREFIX}/flags/<key>", methods=["PUT"])
@returns_json
@admin_required()
def replace_flag(key):
    return _update(key, replace=True)


@bp.route(f"{PREFIX}/flags/<key>", methods=["PATCH"])
@returns_json
@admin_required()
def patch_flag(key):
    return _update(key, replace=False)


@bp.route(f"{PREFIX}/flags/<key>", methods=["DELETE"])
@returns_json
@admin_required()
def delete_flag(key):
    db = get_db()
    current = db.flags.find_one({"_id": key})
    if current is None:
        return not_found("Flag")
    db.flags.delete_one({"_id": key})
    service.bump_version(db)
    record(db, "flag.delete", "flag", key, _snapshot(current), None)
    return "", 204


@bp.route(f"{PREFIX}/flags/<key>/evaluate", methods=["GET"])
@returns_json
@admin_required()
def evaluate_flag(key):
    db = get_db()
    doc = db.flags.find_one({"_id": key})
    if doc is None:
        return not_found("Flag")
    user = db.users.find_one({"_id": request.args.get("user_id", "")}, {"language": 1, "cohorts": 1}) \
        if request.args.get("user_id") else None
    if request.args.get("user_id") and user is None:
        return not_found("User")
    user_id, locale, roles, cohorts = service._context(user, db)
    in_bucket = user_id is not None and \
        service.bucket(doc.get("salt") or key, user_id) < doc.get("rollout", 0) * service.BUCKETS // 100
    return _dump({"flag": key, "user_id": user_id, "value": service.evaluate_doc(doc, user_id, locale, roles, cohorts),
                  "bucket": service.bucket(doc.get("salt") or key, user_id) if user_id else None,
                  "in_rollout": in_bucket, "targeting_matches": service._matches(doc.get("targeting"), locale,
                                                                                 roles, cohorts),
                  "context": {"locale": locale, "roles": sorted(roles), "cohorts": sorted(cohorts)}})


@bp.route(f"{PREFIX}/users/<user_id>/cohorts", methods=["PUT"])
@returns_json
@admin_required()
def set_user_cohorts(user_id):
    body = CohortsBody(**json_body())
    bad = [c for c in body.cohorts if not isinstance(c, str) or not LABEL_RE.match(c)]
    if bad:
        return error(400, "Cohorts are short lowercase labels.", code="VALIDATION_ERROR",
                     fields=[{"field": "cohorts", "rule": "format"}])
    db = get_db()
    user = db.users.find_one({"_id": user_id}, {"cohorts": 1})
    if user is None:
        return not_found("User")
    cohorts = sorted(set(body.cohorts))
    db.users.update_one({"_id": user_id}, {"$set": {"cohorts": cohorts}})
    record(db, "user.cohorts", "user", user_id, {"cohorts": user.get("cohorts") or []}, {"cohorts": cohorts})
    return _dump({"user_id": user_id, "cohorts": cohorts})
