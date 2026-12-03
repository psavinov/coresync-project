"""Admin API for the suggestion catalogue (I-03.14). Same gate as every admin endpoint (`rbac/admin.py`).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/suggestions/<kind>?active=true\|false&q=&limit=&skip=` | `kind`: values, goals, actions |
| `GET /api/v1/admin/suggestions/<kind>/<id>` | One template (all languages, managed fields) |
| `POST /api/v1/admin/suggestions/<kind>` | Create (409 `TEMPLATE_EXISTS`) |
| `PUT /api/v1/admin/suggestions/<kind>/<id>` | Replace its content (`version + 1`); `active: true` reactivates |
| `DELETE /api/v1/admin/suggestions/<kind>/<id>` | Deactivate (never deleted: user links via `template_key` stay valid) |
| `POST /api/v1/admin/suggestions/import` | `{"dry_run": true}`: run the content importer (I-03.03) and get its diff |

Validation is the importer's: the edited template is checked **inside the whole catalogue** with
`validate_catalogue` (schema, en/ru/es, references, unique ids and titles), so the API can't store what an import
would refuse. Managed fields (`popularity`, `acceptance`, `embedding`, `order`, `version`, `updated_at`) can't be
set. Changes are audited (`suggestion.create` / `.update` / `.deactivate` / `.import`).

**The content files stay the source of truth**: the next import from `content/suggestions/` replaces API edits
with the files' version (and deactivates templates created only through the API). Make lasting changes in the
files too; the API is for fixing a typo or switching a bad suggestion off now, without a deploy.
"""
import json
import re

from flask import Blueprint, request

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac.admin import admin_required, record
from suggestions.importer import COLLECTIONS, MANAGED, run_import
from suggestions.models import validate_catalogue
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import utcnow

bp = Blueprint("suggestions_admin", __name__)
PREFIX = "/api/v1/admin/suggestions"
NOT_CONTENT = MANAGED | {"order"}
MAX_LIMIT = 200


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _content(doc):
    """A stored template as importer input (`id`, content fields only)."""
    raw = {k: v for k, v in doc.items() if k not in NOT_CONTENT}
    raw["id"] = doc["_id"]
    if "active" in doc:
        raw["active"] = doc["active"]
    return raw


def _catalogue(db):
    return {kind: [_content(d) for d in db[collection].find({}, {"embedding": 0}).sort("order", 1)]
            for kind, collection in COLLECTIONS.items()}


def _validate(db, kind, template, replace_id=None):
    """Errors (strings) for the catalogue with `template` added or replacing `replace_id`; [] when valid."""
    raw = _catalogue(db)
    raw[kind] = [t for t in raw[kind] if t["id"] != replace_id] + [template]
    _, errors = validate_catalogue(raw)
    return errors


def _bad_kind(kind):
    return None if kind in COLLECTIONS else not_found("Template kind")


def _body_template(body):
    if not isinstance(body, dict):
        return None, error(400, "Expected a JSON object.", code="VALIDATION_ERROR")
    managed = sorted(set(body) & (NOT_CONTENT - {"active", "_id"}))
    if managed:
        return None, error(400, f"Managed field(s) can't be set: {', '.join(managed)}", code="VALIDATION_ERROR",
                           fields=[{"field": f, "rule": "managed"} for f in managed])
    template = {k: v for k, v in body.items() if k != "_id"}
    if "_id" in body and "id" not in body:
        template["id"] = body["_id"]
    return template, None


def _invalid(errors):
    return error(400, "The template is invalid.", code="VALIDATION_ERROR",
                 fields=[{"field": e.split(":", 1)[0], "rule": "invalid", "message": e.split(":", 1)[-1].strip()}
                         for e in errors[:50]])


@bp.route(f"{PREFIX}/<kind>", methods=["GET"])
@returns_json
@admin_required()
def list_templates(kind):
    problem = _bad_kind(kind)
    if problem:
        return problem
    query = {}
    if request.args.get("active") in ("true", "false"):
        query["active"] = request.args["active"] == "true"
    q = (request.args.get("q") or "").strip()[:100]
    if q:
        query["_id"] = {"$regex": re.escape(q)}
    try:
        limit = max(1, min(int(request.args.get("limit", 50)), MAX_LIMIT))
        skip = max(0, int(request.args.get("skip", 0)))
    except ValueError:
        limit, skip = 50, 0
    collection = get_db()[COLLECTIONS[kind]]
    items = list(collection.find(query, {"embedding": 0}).sort("_id", 1).skip(skip).limit(limit))
    return _dump({"items": items, "total": collection.count_documents(query), "limit": limit, "skip": skip})


@bp.route(f"{PREFIX}/<kind>/<template_id>", methods=["GET"])
@returns_json
@admin_required()
def get_template(kind, template_id):
    problem = _bad_kind(kind)
    if problem:
        return problem
    doc = get_db()[COLLECTIONS[kind]].find_one({"_id": template_id[:150]}, {"embedding": 0})
    return _dump(doc) if doc else not_found("Template")


@bp.route(f"{PREFIX}/<kind>", methods=["POST"])
@returns_json
@admin_required()
def create_template(kind):
    problem = _bad_kind(kind)
    if problem:
        return problem
    template, problem = _body_template(json_body())
    if problem:
        return problem
    db = get_db()
    collection = db[COLLECTIONS[kind]]
    if isinstance(template.get("id"), str) and collection.find_one({"_id": template["id"]}, {"_id": 1}):
        return error(409, f"Template {template['id']!r} already exists.", code="TEMPLATE_EXISTS")
    errors = _validate(db, kind, template)
    if errors:
        return _invalid(errors)
    last = collection.find_one({}, {"order": 1}, sort=[("order", -1)])
    doc = {**{k: v for k, v in template.items() if k != "id"}, "_id": template["id"],
           "active": template.get("active", True), "order": ((last or {}).get("order") or 0) + 1,
           "version": 1, "popularity": 0, "updated_at": utcnow()}
    doc = _normalised(kind, doc)
    collection.insert_one(doc)
    record(db, "suggestion.create", kind[:-1], doc["_id"], None, _content(doc))
    return _dump(doc, 201)


def _normalised(kind, doc):
    """Stored like the importer stores it (model defaults filled, whitespace stripped)."""
    from suggestions.models import ActionTemplate, GoalTemplate, ValueTemplate
    model = {"values": ValueTemplate, "goals": GoalTemplate, "actions": ActionTemplate}[kind]
    clean = model.model_validate(_content(doc)).model_dump(mode="json", exclude={"popularity", "version"})
    clean.pop("id")
    return {**{k: doc[k] for k in NOT_CONTENT if k in doc}, **clean, "_id": doc["_id"]}


@bp.route(f"{PREFIX}/<kind>/<template_id>", methods=["PUT"])
@returns_json
@admin_required()
def replace_template(kind, template_id):
    problem = _bad_kind(kind)
    if problem:
        return problem
    template, problem = _body_template(json_body())
    if problem:
        return problem
    if template.get("id", template_id) != template_id:
        return error(400, "The id can't be changed.", code="VALIDATION_ERROR",
                     fields=[{"field": "id", "rule": "immutable"}])
    template["id"] = template_id
    db = get_db()
    collection = db[COLLECTIONS[kind]]
    current = collection.find_one({"_id": template_id})
    if current is None:
        return not_found("Template")
    template.setdefault("active", current.get("active", True))
    errors = _validate(db, kind, template, replace_id=template_id)
    if errors:
        return _invalid(errors)
    kept = {k: current[k] for k in NOT_CONTENT if k in current}
    doc = _normalised(kind, {**kept, **{k: v for k, v in template.items() if k != "id"}, "_id": template_id})
    doc["version"] = current.get("version", 1) + 1
    doc["updated_at"] = utcnow()
    collection.replace_one({"_id": template_id}, doc)
    record(db, "suggestion.update", kind[:-1], template_id, _content(current), _content(doc))
    return _dump({k: v for k, v in doc.items() if k != "embedding"})


@bp.route(f"{PREFIX}/<kind>/<template_id>", methods=["DELETE"])
@returns_json
@admin_required()
def deactivate_template(kind, template_id):
    problem = _bad_kind(kind)
    if problem:
        return problem
    db = get_db()
    collection = db[COLLECTIONS[kind]]
    current = collection.find_one({"_id": template_id[:150]}, {"active": 1})
    if current is None:
        return not_found("Template")
    if current.get("active", True):
        collection.update_one({"_id": current["_id"]}, {"$set": {"active": False, "updated_at": utcnow()},
                                                        "$inc": {"version": 1}})
        record(db, "suggestion.deactivate", kind[:-1], current["_id"], {"active": True}, {"active": False})
    return "", 204


@bp.route(f"{PREFIX}/import", methods=["POST"])
@returns_json
@admin_required()
def import_templates():
    body = json_body() if request.data else {}
    dry_run = bool(body.get("dry_run", False))
    db = get_db()
    result = run_import(db, dry_run=dry_run)
    if not dry_run and result["ok"]:
        record(db, "suggestion.import", "catalogue", "content", None,
               {"changes": result["changes"], "summary": result["summary"]})
    return _dump({**result, "dry_run": dry_run}, 200 if result["ok"] else 400)
