"""Web vitals beacon (OB-22, plans/2026-Improvements/Observability/OB-22-web-vitals-beacon.md).

`POST /api/v1/telemetry/vitals` - the SPA reports LCP, INP, CLS and TTFB of one page view, only when the visitor
allowed analytics in the cookie choice (docs/privacy/business-metrics.md §7: reading the Performance API is
ePrivacy Art. 5(3) access, so it needs consent). Body, at most MAX_BODY bytes:

    {"route_group": "today", "metrics": {"LCP": 1820.4, "INP": 96, "CLS": 0.02, "TTFB": 310.7}}

LCP, INP and TTFB in milliseconds (as the web-vitals library reports them), CLS unitless; at least one metric.

The endpoint is public, so it is built so it can't be used to inflate series, inject labels or track anyone:

* the only thing it does is observe the values on two histograms whose labels come from closed lists
  (`metric`, `route_group`); a name outside the lists, an extra key, a non-number or a body over MAX_BODY is refused
  with 400 and counted on `coresync_web_vitals_rejected_total{reason}` - nothing is observed, no series appears;
* values are clamped to a sane range, so a forged value lands in the outer buckets and can't distort the sums much;
* no cookie, auth header or user id is read, nothing is set, nothing is stored or logged (the access log has the
  route template, status and duration only); the client IP is used only as the rate-limiter key (`telemetry_vitals`,
  a Redis counter that expires with its window);
* `Content-Type: application/json` is required: a cross-site page can't send that without a CORS preflight, which
  only the configured SPA origins pass. There is no state and no cookie, so CSRF protection isn't needed.
"""
import json
import math

from api_docs import api_doc
from flask import Blueprint, Response, request

import metrics
from metrics.definitions import WEB_VITALS_ROUTE_GROUPS, WEB_VITALS_TIMED
from util.http import error
from util.rate_limit import rate_limit

bp = Blueprint("telemetry", __name__)

MAX_BODY = 1024
MAX_MS = 60_000.0          # a minute: anything slower is a broken measurement, kept in the top bucket
MAX_CLS = 10.0
METRIC_NAMES = (*WEB_VITALS_TIMED, "CLS")
ROUTE_GROUPS = frozenset(WEB_VITALS_ROUTE_GROUPS)


class Rejected(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _reject_constant(name):
    raise ValueError(name)          # NaN / Infinity are not JSON numbers


def _number(value, upper):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise Rejected("schema")
    return min(max(float(value), 0.0), upper)


def parse(raw):
    """The (route group, {metric: value}) of a beacon body; values in seconds (CLS unitless). Raises Rejected."""
    if len(raw) > MAX_BODY:
        raise Rejected("size")
    try:
        payload = json.loads(raw, parse_constant=_reject_constant)
    except (ValueError, UnicodeDecodeError):
        raise Rejected("schema") from None
    if not isinstance(payload, dict) or set(payload) != {"route_group", "metrics"}:
        raise Rejected("schema")
    group, values = payload["route_group"], payload["metrics"]
    if not isinstance(group, str) or group not in ROUTE_GROUPS:
        raise Rejected("schema")
    if not isinstance(values, dict) or not values or not set(values) <= set(METRIC_NAMES):
        raise Rejected("schema")
    out = {}
    for name, value in values.items():
        out[name] = _number(value, MAX_CLS) if name == "CLS" else _number(value, MAX_MS) / 1000.0
    return group, out


@bp.route("/api/v1/telemetry/vitals", methods=["POST"])
@rate_limit(30, 60, "telemetry_vitals")
@api_doc(summary="Receive the SPA's web vitals for one page view (anonymous, consent-gated in the SPA)",
         request={"type": "object", "description": "{route_group, metrics: {LCP, INP, CLS, TTFB}}"},
         success=204, errors={400: {"INVALID_BEACON"}})
def receive_vitals():
    try:
        if (request.content_length or 0) > MAX_BODY:
            raise Rejected("size")
        if request.mimetype != "application/json":
            raise Rejected("schema")
        group, values = parse(request.stream.read(MAX_BODY + 1))
    except Rejected as exc:
        metrics.count("web_vitals_rejected_total", reason=exc.reason)
        body, status = error(400, "Invalid web vitals beacon.", code="INVALID_BEACON")
        return Response(body, status, mimetype="application/json")
    for name, value in values.items():
        if name == "CLS":
            metrics.observe("web_vitals_cls", value, route_group=group)
        else:
            metrics.observe("web_vitals_seconds", value, metric=name, route_group=group)
    return Response(status=204, mimetype="application/json")
