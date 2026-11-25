"""Error tracking endpoints (plans/11 I-12.12).

* `POST /api/v1/client-errors` - the SPA reports uncaught errors (no login
  needed: errors happen on the sign-in screen too). Rate-limited per IP.
* `GET /api/v1/admin/errors` - staff list of error groups, newest first.
* `GET /api/v1/admin/errors/<fingerprint>` - one group with its stack.
"""
import json

import pymongo
from flask import Blueprint, request
from pydantic import BaseModel, ConfigDict, Field

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.staff_required import staff_required
from util.error_tracking import COLLECTION, SOURCES, capture_client_error
from util.http import json_body, not_found
from util.json_util import custom_json_util
from util.rate_limit import rate_limit

bp = Blueprint("errors", __name__)


def dumps(data):
    return json.dumps(data, default=custom_json_util)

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
    payload = ClientError.model_validate(json_body()).model_dump()
    if payload["route"]:
        payload["route"] = payload["route"].split("?", 1)[0].split("#", 1)[0]
    fp = capture_client_error(payload)
    return json.dumps({"id": fp}), 202


def _summary(doc):
    return {k: doc.get(k) for k in ("_id", "source", "type", "message", "count", "first_seen", "last_seen",
                                    "routes", "request_ids", "last")}


@bp.route("/api/v1/admin/errors", methods=["GET"])
@staff_required
@returns_json
def list_errors():
    query = {}
    source = request.args.get("source")
    if source in SOURCES:
        query["source"] = source
    try:
        limit = max(1, min(MAX_PAGE, int(request.args.get("limit", 50))))
        offset = max(0, int(request.args.get("offset", 0)))
    except ValueError:
        limit, offset = 50, 0
    sort = "count" if request.args.get("sort") == "count" else "last_seen"
    cursor = (get_db()[COLLECTION].find(query, {"stack": 0, "frames": 0})
              .sort(sort, pymongo.DESCENDING).skip(offset).limit(limit))
    return dumps({"items": [_summary(d) for d in cursor],
                  "total": get_db()[COLLECTION].count_documents(query), "limit": limit, "offset": offset})


@bp.route("/api/v1/admin/errors/<fingerprint>", methods=["GET"])
@staff_required
@returns_json
def get_error(fingerprint):
    doc = get_db()[COLLECTION].find_one({"_id": fingerprint})
    if doc is None:
        return not_found("Error group")
    return dumps(doc)
