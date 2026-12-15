"""Application factory (BE-02).

Controllers expose Blueprints and never import the app object, so the app can
be created by `python main.py`, `flask --app main run` or `gunicorn main:app`
without the circular-import double app.
"""
import logging

from flask import Flask, Response
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from config import load_config
from util.error_tracking import capture_exception
from util.http import error, validation_fields
from util.logging_setup import configure_logging, init_request_logging
from util.security_headers import init_security_headers
from util.rate_limit import init_rate_limiter
from util.metrics import init_metrics
from util.api_version import add_versioned_routes

log = logging.getLogger(__name__)

# SF-010: an app-level cap, not only nginx's `client_max_body_size`: above the largest legitimate body (10 MiB
# storage upload, `storage/controller.py`), so no real request changes; bigger ones get 413.
MAX_CONTENT_LENGTH = 12 * 1024 * 1024


class BoundedJSONProvider(DefaultJSONProvider):
    """SF-010: JSON nested past the interpreter's recursion limit is malformed input (400 from `json_body`), not an
    unhandled RecursionError (500 and an error-tracking event)."""

    def loads(self, s, **kwargs):
        try:
            return super().loads(s, **kwargs)
        except RecursionError as exc:
            raise ValueError("JSON nested too deeply") from exc


def _json_response(body_and_status, headers=None):
    body, status = body_and_status
    return Response(body, status, content_type="application/json; charset=utf-8", headers=headers)


def register_error_handlers(app):
    """JSON for every error; never leak internals to the client (BE-12/BE-13)."""

    @app.errorhandler(HTTPException)
    def handle_http_error(exc):
        return _json_response(error(exc.code, exc.description, exc.name))

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc):
        details = "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'body'}: {e['msg']}" for e in exc.errors())
        return _json_response(error(400, f"Invalid request: {details}", code="VALIDATION_ERROR",
                                    fields=validation_fields(exc)))

    from rbac.decorators import Denied

    @app.errorhandler(Denied)
    def handle_rbac_denied(exc):           # check_limit / require_enabled inside a handler (I-07.06)
        return _json_response(exc.response)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc):
        log.exception("Unhandled error")
        from metrics import count
        count("http_exceptions_total", exception=type(exc).__name__)     # OB-03: class name only, never the message
        capture_exception(exc)   # error_events + new-group alert (I-12.12)
        return _json_response(error(500, "Something went wrong, please try again later.", code="SERVER_ERROR"))


def create_app(config_overrides=None, service="api"):
    """`service="api"` (default) or `"events"` (I-08.08: only the SSE blueprint, run under gevent)."""
    app = Flask(__name__)
    app.json = BoundedJSONProvider(app)
    app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
    app.config.update(load_config())
    if config_overrides:
        app.config.update(config_overrides)

    if app.config.get("trust_proxy"):
        # Needed for per-IP rate limiting behind a load balancer.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    CORS(app, origins=app.config.get("cors_origins", "*"), supports_credentials=True,
         allow_headers=["Authorization", "Content-Type", "X-Timezone", "X-CoreSync-Client", "X-Request-ID",
                        "Idempotency-Key", "If-Match", "If-None-Match"],
         expose_headers=["Retry-After", "X-Request-ID", "Idempotent-Replayed", "ETag"])
    configure_logging(app.config.get("log_format") or ("text" if app.config.get("dev_mode") else "json"))
    init_request_logging(app)
    init_security_headers(app)
    init_rate_limiter(app)
    register_error_handlers(app)
    init_metrics(app, service)

    @app.route("/ping")
    def ping():
        return "pong"

    from events.blueprint import bp as events_bp
    from controller.health_controller import bp as health_bp
    if service == "events":
        app.register_blueprint(events_bp)
        app.register_blueprint(health_bp)          # /health/live for the container healthcheck
        add_versioned_routes(app)                  # I-15.01: /api/v1/events/*
        return app

    from auth.auth_controller import bp as auth_bp
    from controller.action_controller import bp as action_bp
    from controller.analytics_controller import bp as analytics_bp
    from controller.csp_report_controller import bp as csp_report_bp
    from controller.error_controller import bp as error_bp
    from controller.telemetry_controller import bp as telemetry_bp
    from controller.goal_controller import bp as goal_bp
    from auth.account import bp as account_bp
    from auth.email_change import bp as email_change_bp
    from auth.consents import bp as consents_bp
    from auth.password_reset import bp as password_reset_bp
    from auth.verification import bp as verification_bp
    from controller.notification_controller import bp as notification_bp
    from controller.report_controller import bp as report_bp
    from controller.user_controller import bp as user_bp
    from controller.value_controller import bp as value_bp
    from suggestions.controller import bp as suggestions_bp
    from controller.action_log_controller import bp as action_log_bp
    from controller.unsubscribe_controller import bp as unsubscribe_bp
    from controller.profile_controller import bp as profile_bp
    from controller.survey_controller import bp as survey_bp
    from auth.mfa import bp as mfa_bp
    from auth.passkeys import bp as passkeys_bp
    from auth.reauth import bp as reauth_bp
    from notifications.controller import bp as inbox_bp
    from rbac.me_controller import bp as rbac_me_bp
    from rbac.admin_controller import bp as rbac_admin_bp
    from flags.admin_controller import bp as flags_admin_bp
    from controller.jobs_admin_controller import bp as jobs_admin_bp
    from experiments.controller import bp as experiments_bp
    from support.admin_controller import bp as support_admin_bp
    from support.accounts_controller import bp as support_accounts_bp
    from support.controller import bp as support_bp
    from storage.controller import bp as storage_bp
    from storage.avatars import bp as avatars_bp
    from places.controller import bp as places_bp
    from social.controller import bp as social_bp
    from social.moderation_controller import bp as social_moderation_bp
    from social.discover import bp as social_discover_bp
    from social.invites import bp as social_invites_bp
    from social.contacts import bp as social_contacts_bp
    from social.chat import bp as social_chat_bp
    from suggestions.admin_controller import bp as suggestions_admin_bp
    from analytics.admin_controller import bp as analytics_admin_bp
    from api_docs.controller import bp as api_docs_bp
    from calendar_feed.controller import bp as calendar_feed_bp
    from auth.token_endpoint import bp as auth_token_bp
    from devices.controller import bp as devices_bp
    from app_config.controller import bp as app_config_bp
    from webhooks.controller import bp as webhooks_bp
    from data_import.controller import bp as data_import_bp
    from ai.controller import bp as ai_bp
    from billing.controller import bp as billing_bp

    for blueprint in (auth_bp, user_bp, notification_bp, report_bp, value_bp,
                      action_bp, goal_bp, health_bp, verification_bp,
                      password_reset_bp, account_bp, error_bp, consents_bp,
                      analytics_bp, suggestions_bp, action_log_bp, unsubscribe_bp, profile_bp, inbox_bp,
                      csp_report_bp, telemetry_bp, email_change_bp, survey_bp, mfa_bp, passkeys_bp, reauth_bp, rbac_me_bp, rbac_admin_bp, flags_admin_bp, jobs_admin_bp, experiments_bp, support_admin_bp, support_accounts_bp, support_bp, storage_bp, avatars_bp, places_bp, social_bp, social_moderation_bp, social_discover_bp, social_invites_bp, social_contacts_bp, social_chat_bp, suggestions_admin_bp, analytics_admin_bp, api_docs_bp, calendar_feed_bp, auth_token_bp, devices_bp, app_config_bp, webhooks_bp, data_import_bp, ai_bp, billing_bp):
        app.register_blueprint(blueprint)

    from util.derived_signals import register as register_derived_signals
    register_derived_signals(app)              # I-05.20: edits mark the profile's derived signals as due

    if app.config.get("dev_mode"):
        from controller.dev_email_controller import bp as dev_email_bp
        app.register_blueprint(dev_email_bp)
    # Single-process development (and tests): the API serves /events/* too; production runs events_app.py.
    if app.config.get("dev_mode") or app.config.get("events_in_api"):
        app.register_blueprint(events_bp)

    add_versioned_routes(app)                      # I-15.01: everything under /api/v1, old paths as aliases
    from util.idempotency import init_idempotency
    init_idempotency(app)                          # I-15.05: after the legacy-path hook (redirects answer first)
    return app
