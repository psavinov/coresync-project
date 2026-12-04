"""API v1 paths (I-15.01, plans/15): every route is served under `/api/v1`; the old paths stay as aliases for one
release, then redirect.

`add_versioned_routes(app)` runs after all blueprints are registered and adds `/api/v1<rule>` for each route that
isn't versioned yet, pointing at the same view (same endpoint name, so behaviour is identical). Routes that already
live under `/api/v1` (admin, storage, avatars, CSP reports…) and infrastructure paths (`/health/*`, `/metrics`,
`/ping`) are left alone.

`LEGACY_API_PATHS` decides what an old path does:

* `alias` (default, the alias release): answers as before, plus `Deprecation` (RFC 9745), `Sunset` (RFC 8594,
  `LEGACY_API_SUNSET`, default 2027-03-01) and `Link: </api/v1/…>; rel="successor-version"`.
* `redirect` (the release after): 308 to the `/api/v1` path; method and body are kept.
* `off`: 404, as if the alias never existed.

New routes are written without the prefix and get both paths until `off`; once `off` ships, the next step is to
register blueprints under the prefix directly and drop this module.
"""
import datetime as dt
from email.utils import format_datetime

from flask import abort, g, redirect, request

PREFIX = "/api/v1"
UNVERSIONED = ("/health", "/metrics", "/ping", "/static")
MODES = ("alias", "redirect", "off")
DEPRECATED_AT = dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc)
DEFAULT_SUNSET = "2027-03-01"
EXTENSION_KEY = "coresync_legacy_rules"


def canonical_rule(rule):
    """The rule without the version prefix: the same name for both paths (logs, derived-signal watches)."""
    return rule[len(PREFIX):] if rule.startswith(PREFIX + "/") else rule


def _skip(rule):
    return rule.startswith(PREFIX + "/") or rule == PREFIX or any(
        rule == p or rule.startswith(p + "/") for p in UNVERSIONED)


def add_versioned_routes(app):
    legacy = set()
    for rule in list(app.url_map.iter_rules()):
        if _skip(rule.rule) or rule.endpoint == "static":
            continue
        app.add_url_rule(PREFIX + rule.rule, endpoint=rule.endpoint, defaults=rule.defaults,
                         methods=sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}),
                         strict_slashes=rule.strict_slashes)
        legacy.add(rule.rule)
    app.extensions[EXTENSION_KEY] = legacy
    mode = str(app.config.get("legacy_api_paths") or "alias").lower()
    if mode not in MODES:
        raise ValueError(f"LEGACY_API_PATHS must be one of {', '.join(MODES)}")
    sunset = dt.datetime.fromisoformat(str(app.config.get("legacy_api_sunset") or DEFAULT_SUNSET)).replace(
        tzinfo=dt.timezone.utc)

    @app.before_request
    def _legacy_path():
        rule = request.url_rule
        if rule is None or rule.rule not in legacy:
            return None
        if mode == "off":
            abort(404, description="Not found. This API lives under /api/v1.")
        if mode == "redirect" and request.method != "OPTIONS":
            target = PREFIX + request.full_path.rstrip("?") if request.query_string else PREFIX + request.path
            return redirect(target, code=308)
        g.legacy_api_path = True
        return None

    @app.after_request
    def _deprecation_headers(response):
        if getattr(g, "legacy_api_path", False):
            response.headers.setdefault("Deprecation", f"@{int(DEPRECATED_AT.timestamp())}")   # a route's own wins
            response.headers.setdefault("Sunset", format_datetime(sunset, usegmt=True))
            response.headers.add("Link", f'<{PREFIX}{request.path}>; rel="successor-version"')
        return response
