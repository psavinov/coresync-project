"""`GET /api/v1/app-config` (I-15.11, plans/15 §15.2): what a native app needs before anything else.

Public and cacheable (no user data): the API version, per platform the minimum supported and latest app version
and store link, feature hints, and an optional maintenance message, all from config (APP_* settings). With
`?platform=ios|android&version=1.2.3` the answer also says whether that build must update (`required`: below the
minimum, the app should block with a link to the store), should (`recommended`: below the latest) or not (`none`).
`Cache-Control: public, max-age=300` plus an ETag (304 on If-None-Match), so apps can check on every launch.
"""
import hashlib
import json

from flask import Blueprint, Response, current_app, request
from packaging.version import InvalidVersion, Version

from api_docs import api_doc
from util.http import error
from util.rate_limit import rate_limit

bp = Blueprint("app_config", __name__)
PLATFORMS = ("ios", "android")
API_VERSION = "1"
MAX_AGE = 300


def _version(raw):
    try:
        return Version(str(raw)) if raw not in (None, "") else None
    except InvalidVersion:
        return None


def build_config(config):
    hints = config.get("app_feature_hints") or ""
    hints = [h.strip() for h in (hints.split(",") if isinstance(hints, str) else hints) if str(h).strip()]
    platforms = {}
    for platform in PLATFORMS:
        platforms[platform] = {
            "min_supported_version": config.get(f"app_min_version_{platform}") or None,
            "latest_version": config.get(f"app_latest_version_{platform}") or None,
            "store_url": config.get(f"app_store_url_{platform}") or None,
        }
    return {"api_version": API_VERSION, "platforms": platforms, "features": sorted(set(hints)),
            "maintenance": {"message": config.get("app_maintenance_message") or None}}


def update_status(platform_config, version):
    """`required` below the minimum, `recommended` below the latest, else `none`."""
    current = _version(version)
    minimum = _version(platform_config.get("min_supported_version"))
    latest = _version(platform_config.get("latest_version"))
    if minimum and current < minimum:
        return "required"
    if latest and current < latest:
        return "recommended"
    return "none"


@bp.route("/app-config", methods=["GET"])
@rate_limit(120, 60, "app_config")
@api_doc(security=[], summary="App configuration for the native apps: supported versions, store links, hints",
         description="Optional `platform` (ios | android) and `version` add `update: required | recommended | "
                     "none` for that build. Cacheable (5 min, ETag). See docs/api/app-config.md.",
         errors={400: {"BAD_REQUEST"}})
def app_config():
    data = build_config(current_app.config)
    platform, version = request.args.get("platform"), request.args.get("version")
    if platform is not None or version is not None:
        if platform not in PLATFORMS or _version(version) is None:
            body, status = error(400, "platform must be ios or android and version like 1.2.3.", code="BAD_REQUEST")
            return Response(body, status, content_type="application/json; charset=utf-8")
        data["update"] = update_status(data["platforms"][platform], version)
    body = json.dumps(data, sort_keys=True)
    tag = '"' + hashlib.sha256(body.encode()).hexdigest()[:32] + '"'
    headers = {"ETag": tag, "Cache-Control": f"public, max-age={MAX_AGE}"}
    if tag in request.headers.get("If-None-Match", ""):
        return Response(status=304, headers=headers)
    return Response(body, 200, content_type="application/json; charset=utf-8", headers=headers)
