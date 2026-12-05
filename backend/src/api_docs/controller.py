"""`GET /api/v1/openapi.json` and the Redoc page (I-15.02).

The public spec leaves out `/admin/*` and dev routes. With `API_DOCS` on (default in dev mode; set it on staging,
never in production) `?staff=1` returns the full spec and `/api/v1/docs` shows it with Redoc, loaded from a pinned
CDN bundle with SRI under a CSP that allows only that script.
"""
import json

from flask import Blueprint, Response, abort, current_app, request

from api_docs.openapi import build_spec

bp = Blueprint("api_docs", __name__)

REDOC_URL = "https://cdn.redoc.ly/redoc/v2.5.1/bundles/redoc.standalone.js"
REDOC_SRI = "sha384-up2uPEo+8XzxuLXKGY4DOk79DbbRclvlcx22QZ60aPWQf8LW69XJ8BWzLFewC05H"
DOCS_CSP = ("default-src 'none'; script-src https://cdn.redoc.ly; style-src 'unsafe-inline'; img-src data: https:; "
            "font-src data: https:; connect-src 'self'; worker-src blob:; frame-ancestors 'none'; base-uri 'none'")
DOCS_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>CoreSync API</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"></head>
<body><redoc spec-url="/api/v1/openapi.json?staff=1"></redoc>
<script src="{src}" integrity="{sri}" crossorigin="anonymous"></script></body></html>
"""
CACHE_KEY = "coresync_openapi"


def spec_json(include_staff):
    """Built once per process and kind (the URL map doesn't change after start-up)."""
    cache = current_app.extensions.setdefault(CACHE_KEY, {})
    if include_staff not in cache:
        cache[include_staff] = json.dumps(build_spec(current_app, include_staff=include_staff), sort_keys=True)
    return cache[include_staff]


@bp.route("/openapi.json")
def openapi():
    staff = request.args.get("staff") in ("1", "true")
    if staff and not current_app.config.get("api_docs"):
        abort(404)
    return Response(spec_json(staff), content_type="application/json; charset=utf-8",
                    headers={"Cache-Control": "no-cache"})


@bp.route("/docs")
def docs():
    if not current_app.config.get("api_docs"):
        abort(404)
    return Response(DOCS_PAGE.format(src=REDOC_URL, sri=REDOC_SRI), content_type="text/html; charset=utf-8",
                    headers={"Content-Security-Policy": DOCS_CSP, "Cache-Control": "no-store"})
