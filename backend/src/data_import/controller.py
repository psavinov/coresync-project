"""`/users/<id>/import` (I-15.14): preview and import values, goals and habits from CSV or JSON."""
import json
from pathlib import Path
from typing import Annotated, Literal, Optional

from flask import Blueprint, g, send_file
from pydantic import BaseModel, ConfigDict, StringConstraints

from analytics import track
from controller.value_controller import next_position
from data_import import parser, service
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.idempotency import idempotent
from util.json_util import custom_json_util
from util.rate_limit import rate_limit
from util.time_util import local_now, resolve_timezone

bp = Blueprint("data_import", __name__)
TEMPLATES = {"coresync.csv": "text/csv", "coresync.json": "application/json", "habits.csv": "text/csv"}
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"


class ImportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: Annotated[str, StringConstraints(min_length=1, max_length=parser.MAX_BYTES)]
    format: Optional[Literal[parser.FORMATS]] = None
    group: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]] = None


def _parse():
    data = ImportRequest(**json_body())
    try:
        return parser.parse(data.content, data.format, data.group)
    except parser.ParseError as exc:
        return None, error(400, str(exc), code=exc.code)


@bp.route("/users/<user_id>/import/preview", methods=["POST"])
@rate_limit(60, 3600, "import_preview")
@returns_json
@token_required
def preview_import(user_id):
    """What importing the file would do, row by row (`new` / `existing` / `invalid` with errors). Nothing is saved."""
    fmt, rows = _parse()
    if fmt is None:
        return rows
    return json.dumps({"format": fmt, **service.preview(get_db(), user_id, rows)}, default=custom_json_util)


@bp.route("/users/<user_id>/import", methods=["POST"])
@rate_limit(20, 3600, "import_commit")
@returns_json
@token_required
@idempotent
def run_import(user_id):
    """Import the valid rows (validated again against the current data); invalid rows are listed and skipped."""
    fmt, rows = _parse()
    if fmt is None:
        return rows
    today = local_now(resolve_timezone(g.current_user)).date()
    result = service.commit(get_db(), user_id, rows, today, next_position)
    track("data_imported", {"format": fmt, **{k: result["summary"][k] for k in ("values", "goals", "actions",
                                                                                "invalid")}}, user_id=user_id)
    return json.dumps({"format": fmt, **result}, default=custom_json_util), 201


@bp.route("/import/templates/<name>", methods=["GET"])
def import_template(name):
    """Starter files: `coresync.csv`, `coresync.json`, `habits.csv` (public, no account needed)."""
    if name not in TEMPLATES:
        return error(404, "No such template.", code="NOT_FOUND")
    response = send_file(TEMPLATE_DIR / name, mimetype=TEMPLATES[name], as_attachment=True, download_name=name,
                         max_age=86400)
    return response
