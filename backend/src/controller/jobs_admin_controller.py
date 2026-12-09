"""Admin API for background jobs (I-12.10, plans/12 §12.5). Same gate as every admin endpoint (`rbac/admin.py`).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/jobs/queues` | Per queue: waiting, delayed (scheduled retries), in progress, dead letters |
| `GET /api/v1/admin/jobs/failed?queue=&limit=` | Dead-lettered messages, newest first: actor, retries, error tail |
| `POST /api/v1/admin/jobs/failed/<id>/retry` | Enqueue it again (retries reset) |
| `POST /api/v1/admin/jobs/failed/<id>/discard` | Delete it |

Retry and discard are audited as `job.retry` / `job.discard` (plus `admin.call`).
"""

from flask import Blueprint, request

from db.connection import get_db
from decorator.returns_json import returns_json
from jobs.inspect import inspector
from rbac.admin import admin_required, record
from util.http import dumps, not_found

bp = Blueprint("jobs_admin", __name__)
PREFIX = "/api/v1/admin/jobs"
MAX_FAILED = 200



@bp.route(f"{PREFIX}/queues", methods=["GET"])
@returns_json
@admin_required()
def job_queues():
    return dumps({"items": inspector().queues()})


@bp.route(f"{PREFIX}/failed", methods=["GET"])
@returns_json
@admin_required()
def failed_jobs():
    try:
        limit = max(1, min(int(request.args.get("limit", 50)), MAX_FAILED))
    except ValueError:
        limit = 50
    queue = (request.args.get("queue") or "").strip()[:100] or None
    return dumps({"items": inspector().failed(queue, limit), "limit": limit})


def _act(failed_id, action):
    done = getattr(inspector(), action)(failed_id[:100])
    if done is None:
        return not_found("Failed job")
    record(get_db(), f"job.{action}", "job", failed_id, None, done)
    return dumps({"id": failed_id, "action": action, **done})


@bp.route(f"{PREFIX}/failed/<failed_id>/retry", methods=["POST"])
@returns_json
@admin_required()
def retry_failed_job(failed_id):
    return _act(failed_id, "retry")


@bp.route(f"{PREFIX}/failed/<failed_id>/discard", methods=["POST"])
@returns_json
@admin_required()
def discard_failed_job(failed_id):
    return _act(failed_id, "discard")
