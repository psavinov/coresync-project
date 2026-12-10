"""Error tracking endpoints (plans/11 I-12.12).

* `POST /api/v1/client-errors` - the SPA reports uncaught errors (no login
  needed: errors happen on the sign-in screen too). Rate-limited per IP.
* `GET /api/v1/admin/errors` - staff list of error groups, newest first.
* `GET /api/v1/admin/errors/<fingerprint>` - one group with its stack.
"""
import json

import pymongo
from flask import Blueprint, request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

import metrics

from db.connection import get_db
from decorator.returns_json import returns_json
from rbac.admin import admin_required
from util.error_tracking import COLLECTION, SOURCES, capture_client_error
from util.http import dumps, json_body, not_found
from util.pagination import offset_page
from util.rate_limit import rate_limit

bp = Blueprint("errors", __name__)


MAX_PAGE = 100


class ClientError(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    type: str = Field("Error", max_length=200)
    message: str = Field("", max_length=2000)
    stack: str = Field("", max_length=20_000)
    route: str | None = Field(None, max_length=300)     # SPA path, without query string
    release: str | None = Field(None, max_length=100)
    request_id: str | None = Field(None, max_length=64)


@bp.route("/api/v1/client-errors", methods=["POST"])
@rate_limit(30, 60, "client_errors")
@returns_json
def report_client_error():
    try:
        payload = ClientError.model_validate(json_body()).model_dump()
    except ValidationError as exc:
        # OB-08: a refused report is visible too (oversize field vs. malformed payload)
        too_long = any(e["type"] in ("string_too_long", "too_long") for e in exc.errors())
        metrics.count("frontend_errors_dropped_total", reason="oversize" if too_long else "invalid")
        raise
    if payload["route"]:
        payload["route"] = payload["route"].split("?", 1)[0].split("#", 1)[0]
    fp = capture_client_error(payload)
    return json.dumps({"id": fp}), 202


def _summary(doc):
    return {k: doc.get(k) for k in ("_id", "source", "type", "message", "count", "first_seen", "last_seen",
                                    "routes", "request_ids", "last")}


@bp.route("/api/v1/admin/errors", methods=["GET"])
@returns_json
@admin_required()
def list_errors():
    query = {}
    source = request.args.get("source")
    if source in SOURCES:
        query["source"] = source
    limit, offset = offset_page(MAX_PAGE)
    sort = "count" if request.args.get("sort") == "count" else "last_seen"
    cursor = (get_db()[COLLECTION].find(query, {"stack": 0, "frames": 0})
              .sort(sort, pymongo.DESCENDING).skip(offset).limit(limit))
    return dumps({"items": [_summary(d) for d in cursor],
                  "total": get_db()[COLLECTION].count_documents(query), "limit": limit, "offset": offset})


@bp.route("/api/v1/admin/errors/<fingerprint>", methods=["GET"])
@returns_json
@admin_required()
def get_error(fingerprint):
    doc = get_db()[COLLECTION].find_one({"_id": fingerprint})
    if doc is None:
        return not_found("Error group")
    return dumps(doc)
