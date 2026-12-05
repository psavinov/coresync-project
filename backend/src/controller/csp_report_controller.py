"""CSP violation reports (plans/11 I-13.03).

* `POST /api/v1/csp-reports` - browsers report violations of the SPA's policy (`report-uri` and `report-to`, see
  frontend/coresync/src/security/headers.js). Anonymous, rate-limited per IP, always 204 so a broken report never
  shows up as an error in the console.
* `GET /api/v1/admin/csp-reports` - staff list of violation groups (`?directive=`, `?sort=count`).
"""
import json
import logging

import pymongo
from api_docs import api_doc
from flask import Blueprint, request

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac.admin import admin_required
from util.csp_reports import COLLECTION, parse_reports, record
from util.json_util import custom_json_util
from util.rate_limit import rate_limit

log = logging.getLogger(__name__)
bp = Blueprint("csp_reports", __name__)

MAX_BODY = 64 * 1024
MAX_PAGE = 100


@bp.route("/api/v1/csp-reports", methods=["POST"])
@rate_limit(60, 60, "csp_reports")
@api_doc(summary="Receive CSP violation reports from browsers (report-uri / report-to)",
         request={"type": ["object", "array"], "description": "application/csp-report or application/reports+json"},
         success=204, errors={413: {"PAYLOAD_TOO_LARGE"}})
def receive_csp_report():
    # Browsers send application/csp-report or application/reports+json, which get_json() doesn't treat as JSON.
    if (request.content_length or 0) > MAX_BODY:
        return "", 413
    raw = request.get_data(cache=False)[:MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return "", 413
    try:
        payload = json.loads(raw or b"null")
    except ValueError:
        return "", 400
    db = get_db()
    user_agent = request.headers.get("User-Agent")
    violations = parse_reports(payload)
    for violation in violations:
        record(db, violation, user_agent)
    if violations:
        log.info("CSP violation(s): %s", ", ".join(f"{v['directive']} {v['blocked']}" for v in violations))
    return "", 204


@bp.route("/api/v1/admin/csp-reports", methods=["GET"])
@returns_json
@admin_required()
def list_csp_reports():
    query = {}
    directive = request.args.get("directive")
    if directive:
        query["directive"] = directive[:100]
    try:
        limit = max(1, min(MAX_PAGE, int(request.args.get("limit", 50))))
        offset = max(0, int(request.args.get("offset", 0)))
    except ValueError:
        limit, offset = 50, 0
    sort = "count" if request.args.get("sort") == "count" else "last_seen"
    collection = get_db()[COLLECTION]
    items = list(collection.find(query, {"expires_at": 0}).sort(sort, pymongo.DESCENDING).skip(offset).limit(limit))
    return json.dumps({"items": items, "total": collection.count_documents(query), "limit": limit, "offset": offset},
                      default=custom_json_util)
