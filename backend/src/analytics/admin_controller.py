"""Admin KPI API (I-14.07). Same gate as every admin endpoint (`rbac/admin.py`).

    GET /api/v1/admin/metrics?days=30 | from=YYYY-MM-DD&to=YYYY-MM-DD   → {columns, items, from, to}
    GET /api/v1/admin/metrics.csv?…                                     → the same rows as CSV (investor updates)
"""
import json

from flask import Blueprint, Response, request

from analytics.dashboard import COLUMNS, date_range, rows, to_csv
from db.connection import get_db
from decorator.returns_json import returns_json
from rbac.admin import admin_required
from util.http import error

bp = Blueprint("analytics_admin", __name__)


def _range():
    try:
        return date_range(request.args), None
    except (ValueError, TypeError) as exc:
        return None, error(400, f"Invalid date range: {exc}", code="VALIDATION_ERROR",
                           fields=[{"field": "from", "rule": "date_range"}])


@bp.route("/api/v1/admin/metrics", methods=["GET"])
@returns_json
@admin_required()
def kpi_metrics():
    span, problem = _range()
    if problem:
        return problem
    first, last = span
    columns = [{"key": name, "description": text} for name, _, text in COLUMNS]
    return json.dumps({"columns": columns, "items": rows(get_db(), first, last), "from": first.isoformat(),
                       "to": last.isoformat()}), 200, {"Cache-Control": "no-store"}


@bp.route("/api/v1/admin/metrics.csv", methods=["GET"])
@returns_json                       # a file download whose errors are still JSON
@admin_required()
def kpi_metrics_csv():
    span, problem = _range()
    if problem:
        return problem
    first, last = span
    name = f"coresync-kpis-{first.isoformat()}-{last.isoformat()}.csv"
    return Response(to_csv(rows(get_db(), first, last)), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"})
