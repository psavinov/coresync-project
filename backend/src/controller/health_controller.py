"""Liveness and readiness probes (plans/11 I-12.04).

* `/health/live`  - the process is up; no dependencies are touched.
* `/health/ready` - every dependency the API needs is reachable, so the
  instance may receive traffic. Each check reports `ok` / `error` /
  `skipped`; any `error` turns the response into a 503.

Checks are registered in `READINESS_CHECKS`, so later work (Redis, applied
migrations) only adds a function here.
"""
import json
import logging

from flask import Blueprint, current_app

from db.connection import get_db
from decorator.returns_json import returns_json
from util.redis_client import get_redis

log = logging.getLogger(__name__)

bp = Blueprint("health", __name__)


def check_mongo():
    get_db().command("ping")
    return "ok"


def check_redis():
    client = get_redis()
    if client is None:
        return "skipped"
    client.ping()
    return "ok"


def check_migrations():
    from migrations import pending_migrations
    return "error" if pending_migrations(get_db()) else "ok"


READINESS_CHECKS = {"mongo": check_mongo, "redis": check_redis, "migrations": check_migrations}


def run_checks(checks):
    results = {}
    for name, check in checks.items():
        try:
            results[name] = check() or "ok"
            if results[name] == "error":
                log.warning("Readiness check %s failed", name)
        except Exception as exc:  # any failure means "not ready"; never leak details
            log.warning("Readiness check %s failed: %s", name, exc.__class__.__name__)
            results[name] = "error"
    return results


def release():
    """The running build (APP_VERSION, set at deploy time; "dev" when unset). BR-04: testers' reports name it."""
    return str(current_app.config.get("app_version") or "dev")


@bp.route("/health/live", methods=["GET"])
@returns_json
def live():
    return json.dumps({"status": "ok", "version": release()})


@bp.route("/version", methods=["GET"])
@returns_json
def version():
    """Public: the API build, to match a tester's report or a deploy against what's running."""
    return json.dumps({"version": release()})


@bp.route("/health/ready", methods=["GET"])
@returns_json
def ready():
    results = run_checks(READINESS_CHECKS)
    healthy = all(status != "error" for status in results.values())
    body = {"status": "ok" if healthy else "error", "checks": results}
    return json.dumps(body), 200 if healthy else 503
