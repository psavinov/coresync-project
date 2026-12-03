"""Admin API: feature registry and roles (I-07.09, plans/07 §7.6). No UI; every call goes through `admin_required`.

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/features` | Registry: `[{key, type, default, period?}]` |
| `GET /api/v1/admin/roles` · `GET …/roles/<id>` | Roles with `active_assignments` |
| `POST …/roles` | Create (`_id`, `name`, `description?`, `features?`, `assignable_by_billing?`); 409 if the id exists |
| `PUT …/roles/<id>` | Replace name/description/features/assignable_by_billing (`built_in` is kept) |
| `PATCH …/roles/<id>/features` | `{"<key>": {...} \\| null}`: set or remove (null = back to the registry default) |
| `DELETE …/roles/<id>` | Only a non-built-in role that isn't the default and has no active assignments (409 otherwise) |

Features are validated against the registry (400 `VALIDATION_ERROR` naming the bad key). Each change bumps the
role's `version` and the global RBAC version (every cached entitlement is dropped, so it applies on the next
request in every process) and writes `role.create` / `role.update` / `role.delete` to `audit_log`.
"""
import json
from typing import Optional

from flask import Blueprint, g
from pydantic import BaseModel, ConfigDict, Field

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac import features as registry
from rbac.admin import actor, admin_required, record
from rbac.models import Role
from rbac.service import bump_global_version, settings
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import utcnow

bp = Blueprint("rbac_admin", __name__)
PREFIX = "/api/v1/admin"
AUDITED_FIELDS = ("name", "description", "features", "assignable_by_billing", "built_in", "version")


class RoleBody(BaseModel):
    """Editable fields of a role (PUT, and POST with `_id`)."""
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    name: str
    description: str = ""
    features: dict = Field(default_factory=dict)
    assignable_by_billing: bool = False


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _active_assignments(db, role_id):
    return db.role_assignments.count_documents({"role": role_id, "active": True})


def _public(db, doc):
    return {**doc, "active_assignments": _active_assignments(db, doc["_id"])}


def _snapshot(doc):
    return {k: doc.get(k) for k in AUDITED_FIELDS if k in doc} if doc else None


def _save(db, role, before, action):
    """Validate (Role model), store and audit; returns the stored document."""
    doc = role.to_bson()
    db.roles.replace_one({"_id": doc["_id"]}, doc, upsert=True)
    bump_global_version(db)
    record(db, action, "role", doc["_id"], _snapshot(before), _snapshot(doc))
    return doc


def _edited(current, **changes):
    return Role(**{**current, **changes, "version": int(current.get("version") or 1) + 1,
                   "updated_at": utcnow(), "updated_by": actor(g.current_user)})


@bp.route(f"{PREFIX}/features", methods=["GET"])
@returns_json
@admin_required()
def list_features():
    return _dump(registry.registry())


@bp.route(f"{PREFIX}/roles", methods=["GET"])
@returns_json
@admin_required()
def list_roles():
    db = get_db()
    return _dump({"items": [_public(db, doc) for doc in db.roles.find().sort("_id", 1)],
                  "default_role": settings(db)["default_role"]})


@bp.route(f"{PREFIX}/roles/<role_id>", methods=["GET"])
@returns_json
@admin_required()
def get_role(role_id):
    db = get_db()
    doc = db.roles.find_one({"_id": role_id})
    return _dump(_public(db, doc)) if doc else not_found("Role")


@bp.route(f"{PREFIX}/roles", methods=["POST"])
@returns_json
@admin_required()
def create_role():
    body = RoleBody(**json_body())
    if not body.id:
        return error(400, "`_id` is required.", code="VALIDATION_ERROR", fields=[{"field": "_id", "rule": "required"}])
    db = get_db()
    role = Role(**body.model_dump(by_alias=True), built_in=False, version=1, updated_at=utcnow(),
                updated_by=actor(g.current_user))
    if db.roles.find_one({"_id": role.id}, {"_id": 1}):
        return error(409, f"Role {role.id!r} already exists.", code="ROLE_EXISTS")
    return _dump(_public(db, _save(db, role, None, "role.create")), 201)


@bp.route(f"{PREFIX}/roles/<role_id>", methods=["PUT"])
@returns_json
@admin_required()
def replace_role(role_id):
    body = RoleBody(**json_body())
    if body.id not in (None, role_id):
        return error(400, "`_id` can't be changed.", code="VALIDATION_ERROR", fields=[{"field": "_id", "rule": "immutable"}])
    db = get_db()
    current = db.roles.find_one({"_id": role_id})
    if current is None:
        return not_found("Role")
    role = _edited(current, **body.model_dump(exclude={"id"}))
    return _dump(_public(db, _save(db, role, current, "role.update")))


@bp.route(f"{PREFIX}/roles/<role_id>/features", methods=["PATCH"])
@returns_json
@admin_required()
def patch_role_features(role_id):
    changes = json_body()
    db = get_db()
    current = db.roles.find_one({"_id": role_id})
    if current is None:
        return not_found("Role")
    features = dict(current.get("features") or {})
    for key, value in changes.items():
        if value is None:
            features.pop(key, None)
        else:
            features[key] = value
    unknown = [key for key in changes if key not in registry.FEATURES]
    if unknown:
        return error(400, f"Unknown feature: {', '.join(sorted(unknown))}", code="VALIDATION_ERROR",
                     fields=[{"field": key, "rule": "unknown_feature"} for key in sorted(unknown)])
    role = _edited(current, features=features)                  # whole map: keys contain dots
    return _dump(_public(db, _save(db, role, current, "role.update")))


@bp.route(f"{PREFIX}/roles/<role_id>", methods=["DELETE"])
@returns_json
@admin_required()
def delete_role(role_id):
    db = get_db()
    current = db.roles.find_one({"_id": role_id})
    if current is None:
        return not_found("Role")
    if current.get("built_in"):
        return error(409, "Built-in roles can't be deleted.", code="ROLE_BUILT_IN")
    if settings(db)["default_role"] == role_id:
        return error(409, "The default role can't be deleted.", code="ROLE_IS_DEFAULT")
    if _active_assignments(db, role_id):
        return error(409, "Revoke this role from its users first.", code="ROLE_IN_USE")
    db.roles.delete_one({"_id": role_id})
    bump_global_version(db)
    record(db, "role.delete", "role", role_id, _snapshot(current), None)
    return "", 204
