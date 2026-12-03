"""Experiments API (I-14.10). Admin routes use the gate of every admin endpoint (`rbac/admin.py`).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/experiments` · `GET …/experiments/<key>` | List / read |
| `POST …/experiments` | Create a draft: `_id`, `flag` (a variant flag), `control`, `metric` (an events.json event), `baseline`, `mde`, optional `alpha` (0.05), `power` (0.8), `description`, `hypothesis` |
| `PATCH …/experiments/<key>` | Edit a draft; once started only `description` / `hypothesis` (409 `EXPERIMENT_LOCKED`) |
| `POST …/experiments/<key>/start` · `…/stop` | Start (fixes `min_sample_per_arm`; one running experiment per flag) / stop |
| `GET …/experiments/<key>/results` | Arms, z-test p-values, P(better), verdict `collecting` / `no_difference` / `winner` |
| `DELETE …/experiments/<key>` | Drafts only |
| `POST /api/v1/me/experiments/<key>/exposure` | The SPA: `{variant}` for the signed-in user (null = not in it); logs the exposure |

Changes are audited as `experiment.create` / `.update` / `.start` / `.stop` / `.delete`.
"""
import json

from flask import Blueprint, g
from pydantic import ValidationError

from analytics.events import EVENTS
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from experiments.models import PREREGISTERED, Experiment
from experiments.service import COLLECTION, arms_of, expose, min_sample, results
from rbac.admin import actor, admin_required, record
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from util.time_util import utcnow

bp = Blueprint("experiments", __name__)
PREFIX = "/api/v1/admin/experiments"
EDITABLE = {"description", "hypothesis", *PREREGISTERED}


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _invalid(exc):
    fields = [{"field": ".".join(str(p) for p in e["loc"]) or "body", "rule": e["type"], "message": e["msg"]}
              for e in exc.errors()]
    return error(400, "Invalid experiment.", code="VALIDATION_ERROR", fields=fields)


def _check_refs(db, exp):
    """The flag must be a variant flag with the control among its arms; the metric a known event."""
    flag = db.flags.find_one({"_id": exp.flag})
    if flag is None or flag.get("type") != "variant" or len(arms_of(flag)) < 2:
        return error(400, "`flag` must be an existing variant flag with at least two arms.", code="VALIDATION_ERROR",
                     fields=[{"field": "flag", "rule": "variant_flag"}])
    if exp.control not in arms_of(flag):
        return error(400, "`control` must be one of the flag's variants.", code="VALIDATION_ERROR",
                     fields=[{"field": "control", "rule": "variant"}])
    if exp.metric not in EVENTS or exp.metric == "experiment_exposed":
        return error(400, "`metric` must be an analytics event.", code="VALIDATION_ERROR",
                     fields=[{"field": "metric", "rule": "event"}])
    return None


def _snapshot(doc):
    return {k: doc.get(k) for k in (*EDITABLE, "status", "min_sample_per_arm")} if doc else None


def _save(db, exp, before, action):
    doc = exp.to_bson()
    db[COLLECTION].replace_one({"_id": doc["_id"]}, doc, upsert=True)
    record(db, action, "experiment", doc["_id"], _snapshot(before), _snapshot(doc))
    return doc


def _unknown(body, allowed):
    unknown = sorted(set(body) - allowed)
    if unknown:
        return error(400, f"Unknown field(s): {', '.join(unknown)}", code="VALIDATION_ERROR",
                     fields=[{"field": f, "rule": "unknown"} for f in unknown])
    return None


@bp.route(PREFIX, methods=["GET"])
@returns_json
@admin_required()
def list_experiments():
    return _dump({"items": list(get_db()[COLLECTION].find().sort("created_at", -1).limit(200))})


@bp.route(PREFIX, methods=["POST"])
@returns_json
@admin_required()
def create_experiment():
    body = json_body()
    problem = _unknown(body, EDITABLE | {"_id"})
    if problem:
        return problem
    try:
        exp = Experiment(**body, updated_by=actor(g.current_user))
    except (ValidationError, TypeError) as exc:
        return _invalid(exc) if isinstance(exc, ValidationError) else error(400, "Invalid experiment.",
                                                                           code="VALIDATION_ERROR")
    db = get_db()
    problem = _check_refs(db, exp)
    if problem:
        return problem
    if db[COLLECTION].find_one({"_id": exp.id}, {"_id": 1}):
        return error(409, f"Experiment {exp.id!r} already exists.", code="EXPERIMENT_EXISTS")
    return _dump(_save(db, exp, None, "experiment.create"), 201)


def _load(key):
    return get_db()[COLLECTION].find_one({"_id": key})


@bp.route(f"{PREFIX}/<key>", methods=["GET"])
@returns_json
@admin_required()
def get_experiment(key):
    doc = _load(key)
    return _dump(doc) if doc else not_found("Experiment")


@bp.route(f"{PREFIX}/<key>", methods=["PATCH"])
@returns_json
@admin_required()
def update_experiment(key):
    current = _load(key)
    if current is None:
        return not_found("Experiment")
    body = json_body()
    problem = _unknown(body, EDITABLE)
    if problem:
        return problem
    locked = sorted(k for k in body if k in PREREGISTERED and body[k] != current.get(k))
    if current["status"] != "draft" and locked:
        return error(409, "Pre-registered fields can't change after the start.", code="EXPERIMENT_LOCKED",
                     fields=[{"field": f, "rule": "locked"} for f in locked])
    try:
        exp = Experiment(**{**current, **body, "updated_at": utcnow(), "updated_by": actor(g.current_user)})
    except ValidationError as exc:
        return _invalid(exc)
    db = get_db()
    problem = _check_refs(db, exp) if current["status"] == "draft" else None
    return problem or _dump(_save(db, exp, current, "experiment.update"))


@bp.route(f"{PREFIX}/<key>/start", methods=["POST"])
@returns_json
@admin_required()
def start_experiment(key):
    db = get_db()
    current = _load(key)
    if current is None:
        return not_found("Experiment")
    if current["status"] != "draft":
        return error(409, "Only a draft can be started.", code="EXPERIMENT_STATE")
    exp = Experiment(**current)
    problem = _check_refs(db, exp)
    if problem:
        return problem
    if db[COLLECTION].find_one({"flag": exp.flag, "status": "running"}, {"_id": 1}):
        return error(409, "Another experiment is already running on this flag.", code="EXPERIMENT_STATE")
    now = utcnow()
    flag = db.flags.find_one({"_id": exp.flag})
    exp = exp.model_copy(update={"status": "running", "started_at": now, "updated_at": now,
                                 "updated_by": actor(g.current_user),
                                 "min_sample_per_arm": min_sample(exp.to_bson(), flag)})
    return _dump(_save(db, exp, current, "experiment.start"))


@bp.route(f"{PREFIX}/<key>/stop", methods=["POST"])
@returns_json
@admin_required()
def stop_experiment(key):
    db = get_db()
    current = _load(key)
    if current is None:
        return not_found("Experiment")
    if current["status"] != "running":
        return error(409, "Only a running experiment can be stopped.", code="EXPERIMENT_STATE")
    now = utcnow()
    exp = Experiment(**{**current, "status": "stopped", "stopped_at": now, "updated_at": now,
                        "updated_by": actor(g.current_user)})
    return _dump(_save(db, exp, current, "experiment.stop"))


@bp.route(f"{PREFIX}/<key>/results", methods=["GET"])
@returns_json
@admin_required()
def experiment_results(key):
    db = get_db()
    current = _load(key)
    if current is None:
        return not_found("Experiment")
    return _dump({"experiment": key, "status": current["status"], "metric": current["metric"],
                  "control": current["control"], **results(db, current)})


@bp.route(f"{PREFIX}/<key>", methods=["DELETE"])
@returns_json
@admin_required()
def delete_experiment(key):
    db = get_db()
    current = _load(key)
    if current is None:
        return not_found("Experiment")
    if current["status"] != "draft":
        return error(409, "Only drafts can be deleted; stop it instead.", code="EXPERIMENT_STATE")
    db[COLLECTION].delete_one({"_id": key})
    record(db, "experiment.delete", "experiment", key, _snapshot(current), None)
    return "", 204


@bp.route("/api/v1/me/experiments/<key>/exposure", methods=["POST"])
@returns_json
@rate_limit(120, 60, "experiment_exposure")
@token_required
def report_exposure(key):
    return _dump({"experiment": key[:60], "variant": expose(key[:60], g.current_user)})
