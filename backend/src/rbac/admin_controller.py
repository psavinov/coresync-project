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
import datetime as dt
import logging
from typing import Optional

from flask import Blueprint, current_app, g, request
from pydantic import BaseModel, ConfigDict, Field

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac import features as registry
from rbac.admin import actor, admin_required, record
from rbac.assignments import ADMIN_ROLE, LastAdmin, NotAllowed, UnknownRole, grant, revoke
from rbac.models import STAFF_ROLES, Role
from rbac.service import bump_global_version, compute, forget, settings
from notifications import producers
from util.http import dumps, error, json_body, not_found
from util.logging_setup import security_event
from util.time_util import utcnow

bp = Blueprint("rbac_admin", __name__)
PREFIX = "/api/v1/admin"
AUDITED_FIELDS = ("name", "description", "features", "assignable_by_billing", "built_in", "rank", "version")


class RoleBody(BaseModel):
    """Editable fields of a role (PUT, and POST with `_id`)."""
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    name: str
    description: str = ""
    features: dict = Field(default_factory=dict)
    assignable_by_billing: bool = False
    rank: int = Field(default=0, ge=0, le=1000)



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
    return dumps(registry.registry())


@bp.route(f"{PREFIX}/roles", methods=["GET"])
@returns_json
@admin_required()
def list_roles():
    db = get_db()
    return dumps({"items": [_public(db, doc) for doc in db.roles.find().sort("_id", 1)],
                  "default_role": settings(db)["default_role"]})


@bp.route(f"{PREFIX}/roles/<role_id>", methods=["GET"])
@returns_json
@admin_required()
def get_role(role_id):
    db = get_db()
    doc = db.roles.find_one({"_id": role_id})
    return dumps(_public(db, doc)) if doc else not_found("Role")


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
    return dumps(_public(db, _save(db, role, None, "role.create")), 201)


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
    return dumps(_public(db, _save(db, role, current, "role.update")))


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
    return dumps(_public(db, _save(db, role, current, "role.update")))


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


# --- users, audit, settings (I-07.10) ------------------------------------------------------------------------------

AUDIT_PAGE, AUDIT_MAX_PAGE = 50, 200
ASSIGNMENT_FIELDS = ("role", "source", "granted_by", "granted_at", "expires_at", "revoked_at", "revoked_by", "note")


class GrantBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str = Field(min_length=1, max_length=40)
    note: str = Field(min_length=1, max_length=500)          # why: required for every manual grant
    expires_at: Optional[str] = None


class SettingsBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_role: str = Field(min_length=1, max_length=40)


def _when(value, field):
    """ISO date-time (any offset, or naive UTC) → naive UTC; (None, error) when unreadable."""
    try:
        parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None, error(400, f"`{field}` must be an ISO date-time.", code="INVALID_DATE", params={"field": field})
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return parsed, None


def _target_user(db, user_id):
    return db.users.find_one({"_id": user_id}, {"email_verified": 1})


def _assignment(doc, now):
    out = {k: doc.get(k) for k in ASSIGNMENT_FIELDS}
    out["id"] = str(doc["_id"])
    out["active"] = bool(doc.get("active")) and doc.get("revoked_at") is None and (
        doc.get("expires_at") is None or doc["expires_at"] > now)
    return out


def _secret():
    return current_app.config.get("secret_key")


@bp.route(f"{PREFIX}/users/<user_id>/roles", methods=["GET"])
@returns_json
@admin_required()
def user_roles(user_id):
    db = get_db()
    if _target_user(db, user_id) is None:
        return not_found("User")
    now = utcnow()
    docs = [_assignment(d, now) for d in db.role_assignments.find({"user_id": user_id}).sort("granted_at", -1)]
    return dumps({"active": [d for d in docs if d["active"]], "history": [d for d in docs if not d["active"]],
                  "default_role": settings(db)["default_role"]})


@bp.route(f"{PREFIX}/users/<user_id>/entitlements", methods=["GET"])
@returns_json
@admin_required()
def user_entitlements(user_id):
    from rbac.me_controller import plan_of
    db = get_db()
    if _target_user(db, user_id) is None:
        return not_found("User")
    ent, valid_until = compute(db, user_id)                    # fresh, never the cache
    plan, plan_name = plan_of(db, ent)
    return dumps({**ent.as_dict(), "assigned": list(ent.assigned), "plan": plan, "plan_name": plan_name,
                  "valid_until": valid_until})


def _plan(db, user_id):
    """(role id, display name) of the user's effective plan, from fresh entitlements."""
    from rbac.me_controller import plan_of
    return plan_of(db, compute(db, user_id)[0])


def _notify_plan_change(db, user_id, before):
    """B-078: "Your plan changed to <plan>" when a grant or revoke changed the effective plan (staff roles don't)."""
    after = _plan(db, user_id)
    if after[0] != before[0]:
        producers.role_changed(user_id, before[1], after[1], db=db)


@bp.route(f"{PREFIX}/users/<user_id>/roles", methods=["POST"])
@returns_json
@admin_required()
def grant_user_role(user_id):
    body = GrantBody(**json_body())
    db = get_db()
    target = _target_user(db, user_id)
    if target is None:
        return not_found("User")
    expires_at = None
    if body.expires_at:
        expires_at, problem = _when(body.expires_at, "expires_at")
        if problem:
            return problem
        if expires_at <= utcnow():
            return error(400, "`expires_at` must be in the future.", code="INVALID_DATE", params={"field": "expires_at"})
    if body.role in STAFF_ROLES and not target.get("email_verified"):
        return error(409, "Staff roles need a verified email address.", code="EMAIL_NOT_VERIFIED")
    before = _plan(db, user_id)
    try:
        doc, outcome = grant(db, user_id, body.role, granted_by=actor(g.current_user), source="manual",
                             expires_at=expires_at, note=body.note, ip=request.remote_addr, secret=_secret())
    except UnknownRole:
        return error(400, f"Role {body.role!r} doesn't exist.", code="UNKNOWN_ROLE")
    except NotAllowed as exc:
        return error(409, str(exc), code="NOT_ALLOWED")
    forget(user_id)
    _notify_plan_change(db, user_id, before)
    if body.role in STAFF_ROLES:
        security_event("staff_role_granted", user_id, level=logging.WARNING, role=body.role,
                       by=g.current_user["_id"])
    return dumps({"outcome": outcome, "assignment": _assignment(doc, utcnow())}, 201 if outcome == "created" else 200)


@bp.route(f"{PREFIX}/users/<user_id>/roles/<role>", methods=["DELETE"])
@returns_json
@admin_required()
def revoke_user_role(user_id, role):
    db = get_db()
    if _target_user(db, user_id) is None:
        return not_found("User")
    if role == ADMIN_ROLE and user_id == g.current_user["_id"]:
        return error(409, "You can't remove your own admin role.", code="OWN_ADMIN_ROLE")
    note = request.args.get("note", "")[:500]
    before = _plan(db, user_id)
    try:
        outcome = revoke(db, user_id, role, revoked_by=actor(g.current_user), note=note, ip=request.remote_addr,
                         secret=_secret())
    except LastAdmin:
        return error(409, "Can't revoke the last active admin.", code="LAST_ADMIN")
    if outcome == "not_assigned":
        return error(404, "The user doesn't hold this role.", code="NOT_FOUND", params={"entity": "assignment"})
    forget(user_id)
    _notify_plan_change(db, user_id, before)
    return "", 204


@bp.route(f"{PREFIX}/users/<user_id>/sessions", methods=["DELETE"])
@returns_json
@admin_required()
def end_user_sessions(user_id):
    """SF-005 (ASVS V7.4.5): sign a user out everywhere, e.g. after a reported account takeover.

    Bumps `token_version` (every access token, web and native, stops working), deletes every session (refresh
    tokens, push devices, open event streams) and cancels a pending email change an intruder may have started.
    Optional `?note=` (≤500 chars) goes into the audit entry."""
    from auth.email_change import clear_pending_email
    from auth.sessions import revoke_all_sessions
    db = get_db()
    if _target_user(db, user_id) is None:
        return not_found("User")
    if user_id == g.current_user["_id"]:
        return error(409, "Use “Log out everywhere” in your own security settings.", code="OWN_SESSIONS")
    ended = db.sessions.count_documents({"user_id": user_id})
    db.users.update_one({"_id": user_id}, {"$inc": {"token_version": 1}})
    revoke_all_sessions(user_id)
    clear_pending_email(user_id, db=db)
    record(db, "user.sessions_end", "user", user_id, None,
           {"sessions": ended, "note": request.args.get("note", "")[:500] or None})
    security_event("staff_sessions_ended", user_id, level=logging.WARNING, by=g.current_user["_id"], sessions=ended)
    return dumps({"ended": ended})


@bp.route(f"{PREFIX}/audit", methods=["GET"])
@returns_json
@admin_required()
def audit_search():
    """`?actor=user:<id>&target=<id>&target_type=&action=&from=&to=&before=&limit=`, newest first."""
    query = {}
    for arg, field in (("actor", "actor"), ("target", "target_id"), ("target_type", "target_type"),
                       ("action", "action")):
        if request.args.get(arg):
            query[field] = request.args[arg][:200]
    span = {}
    for arg, op in (("from", "$gte"), ("to", "$lt"), ("before", "$lt")):
        if request.args.get(arg):
            when, problem = _when(request.args[arg], arg)
            if problem:
                return problem
            span[op] = min(span[op], when) if op in span else when
    if span:
        query["at"] = span
    try:
        limit = max(1, min(int(request.args.get("limit", AUDIT_PAGE)), AUDIT_MAX_PAGE))
    except ValueError:
        limit = AUDIT_PAGE
    items = []
    for doc in get_db().audit_log.find(query).sort("at", -1).limit(limit):
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)
    next_before = items[-1]["at"] if len(items) == limit else None
    return dumps({"items": items, "limit": limit, "next_before": next_before})


@bp.route(f"{PREFIX}/settings", methods=["GET"])
@returns_json
@admin_required()
def get_settings():
    return dumps(settings(get_db()))


@bp.route(f"{PREFIX}/settings", methods=["PUT"])
@returns_json
@admin_required()
def put_settings():
    body = SettingsBody(**json_body())
    db = get_db()
    role = db.roles.find_one({"_id": body.default_role})
    if role is None:
        return error(400, f"Role {body.default_role!r} doesn't exist.", code="UNKNOWN_ROLE")
    staff = [k for k in ("admin.access", "moderation.access") if (role.get("features") or {}).get(k, {}).get("enabled")]
    if body.default_role in STAFF_ROLES or staff:
        return error(409, "A role with staff access can't be everyone's default.", code="NOT_ALLOWED")
    before = settings(db)
    if before["default_role"] == body.default_role:
        return dumps(before)
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": body.default_role}}, upsert=True)
    bump_global_version(db)
    record(db, "settings.update", "settings", "global", {"default_role": before["default_role"]},
           {"default_role": body.default_role})
    return dumps(settings(db))
