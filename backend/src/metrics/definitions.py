"""Every application metric, declared once (OB-02, plans/2026-Improvements/Observability/Metrics-Catalog.md).

A metric is a name, a type, help text, labels and, for each label, the **closed list of values** it may carry (an
unknown value is counted as `other`). Nothing here imports prometheus_client: `metrics.bind()` builds the objects
lazily (in the worker the multiprocess directory only exists after boot). The HTTP RED metrics are created by
`util/metrics.py` and the dramatiq ones by dramatiq itself; they are documented in the catalog, not declared here.

Adding a metric: add a line to the catalog (§2), an enum next to the definition, and a consumer (panel or alert);
`make metrics-check` enforces all of that (docs/observability/adding-a-metric.md).
"""
from dataclasses import dataclass, field

COUNTER, GAUGE, HISTOGRAM = "counter", "gauge", "histogram"

# Label names that must never exist (user data, high cardinality). Checked by test_metric_cardinality.
FORBIDDEN_LABELS = ("user", "user_id", "email", "ip", "path", "token", "id", "message", "url", "session", "request_id")
MAX_BUCKETS = 12
SERVICES = ("api", "events", "worker", "scheduler")


@dataclass(frozen=True)
class Metric:
    name: str                                     # full name, `coresync_…`
    kind: str
    help: str
    labels: dict = field(default_factory=dict)    # label name -> tuple of allowed values ("other" is implicit)
    buckets: tuple = ()                           # histograms only
    mode: str = ""                                # gauges: multiprocess_mode (livesum, max, liveall, …)
    task: str = ""                                # OB task that owns it


# --- label value lists (closed; each new value needs a catalog line) --------------------------------------------------
SECURITY_EVENTS = (
    "account_deleted", "admin_denied", "authz_denied", "email_change_confirmed", "email_change_requested",
    "email_change_reverted", "feature_denied", "limit_reached", "login_failed", "login_mfa_required",
    "login_succeeded", "login_throttled", "mfa_disabled", "mfa_enabled", "mfa_recovery_codes_regenerated",
    "mfa_throttled", "passkey_added", "passkey_register_failed", "passkey_removed", "password_changed",
    "password_reset_completed", "password_reset_requested", "rate_limited", "reauth_failed", "reauth_required",
    "reauth_succeeded", "refresh_token_reused", "session_revoked", "sessions_revoked_all", "staff_role_granted",
    "staff_sessions_ended",
)
SSE_OUTCOMES = ("opened", "unauthorized", "rejected")
SSE_EVENTS = (        # frame types: notifications.service CONTROL_EVENTS + the ones events/blueprint.py writes itself
    "notification.created", "unread.count", "stream.closed", "notification.read", "notification.read_all",
    "session.revoked", "session.reauth", "chat.message", "chat.read",
)
SSE_CLOSE_REASONS = ("client_gone", "replaced", "revoked", "reauth", "shutdown")
EXCEPTIONS = (
    "ValueError", "KeyError", "TypeError", "AttributeError", "IndexError", "RuntimeError", "AssertionError",
    "ZeroDivisionError", "OSError", "TimeoutError", "ConnectionError", "UnicodeError", "JSONDecodeError",
    "ServerSelectionTimeoutError", "AutoReconnect", "NetworkTimeout", "OperationFailure", "DuplicateKeyError",
    "WriteError", "BulkWriteError", "RedisError", "SMTPException", "HTTPException", "Timeout", "ValidationError",
    "InvalidId", "ExpiredSignatureError", "InvalidTokenError",
)
LIMITERS = (
    "admin", "ai", "app_config", "auth_token", "auth_token_revoke", "avatar_confirm", "avatar_delete", "avatar_get",
    "avatar_upload", "calendar_feed", "challenge", "change_password", "check_ins", "client_errors", "client_events",
    "consents", "csp_reports", "data_export", "delete_account", "device_register", "email_change",
    "email_change_cancel", "email_change_confirm", "experiment_exposure", "forgot_account", "forgot_password",
    "google", "import_commit", "import_preview", "login", "login_account", "mfa", "mfa_disable", "mfa_enable",
    "mfa_login", "mfa_recovery_codes", "mfa_setup", "passkey_delete", "passkey_login", "passkey_login_options",
    "passkey_options", "passkey_register", "passkey_rename", "place", "places", "profile_preview", "profile_update",
    "reauth", "refresh", "report_snapshot", "reset_password", "signup", "social_block", "social_contact_remove",
    "social_eligibility", "social_invite", "social_invite_respond", "social_message", "social_report",
    "storage_get", "storage_put", "suggestion_events", "support_ticket", "survey", "verify_email",
    "verify_email_resend", "webhook_redeliver", "webhook_test", "webhook_write",
)
AUTH_METHODS = ("password", "google", "facebook", "passkey", "mfa_totp", "mfa_recovery", "magic_link")
AUTH_OUTCOMES = ("success", "failure", "throttled")
FAIL_OPEN_OPS = ("check", "reset")
QUEUES = ("default", "email", "analytics", "webhooks")
QUEUE_STATES = ("ready", "delayed", "dead")
# Periodic jobs = actor names in jobs/scheduler.py PERIODIC_JOBS (a test keeps this list complete).
PERIODIC_JOBS = (
    "worker_heartbeat", "purge_archived", "read_bounce_mailbox", "read_support_mailbox", "recompute_due_profiles",
    "recompute_all_profiles", "recompute_due_matches", "recompute_active_matches", "expire_social_invites",
    "purge_social_messages", "send_due_reminders", "route_notifications", "dispatch_weekly_reports",
    "sync_weekly_report_schedules", "dispatch_digests", "sync_digest_schedules", "dispatch_morning_summaries",
    "sync_morning_summary_schedules", "apply_retention", "apply_report_retention", "update_suggestion_popularity",
    "refresh_suggestion_embeddings", "aggregate_metrics_daily", "aggregate_metrics_today",
    "sweep_webhook_deliveries",
)
MONGO_COMMANDS = ("find", "aggregate", "insert", "update", "delete", "findAndModify", "count", "other")
MONGO_ERROR_CLASSES = ("timeout", "duplicate_key", "not_primary", "other")
COLLECTIONS = (
    "abuse_reports", "ai_cache", "blocks", "calendar_feeds", "contacts", "cooldowns", "devices", "idempotency_keys",
    "webhook_deliveries", "webhooks",
    "action_logs", "action_templates", "actions", "altcha_used", "analytics_salts", "audit_log", "consents",
    "content_fingerprints", "conversations", "csp_reports", "deliveries", "digests", "email_tokens", "entity_changes",
    "error_events", "events", "flag_settings", "flags", "goal_templates", "goals", "insight_dismissals", "invites",
    "job_runs", "login_devices", "match_candidates", "messages", "metrics_daily", "notifications", "passkeys",
    "places", "profiles", "rbac_settings", "reminder_schedule", "reminder_skips", "reports", "role_assignments",
    "roles", "schedules", "sessions", "suggestion_events", "support_tickets", "usage_counters", "users",
    "value_templates", "values", "webauthn_challenges", "worker_heartbeats", "fs.files", "fs.chunks",
)
POOL_FAILURES = ("timeout", "connection_error")
REDIS_COMPONENTS = ("rate_limit", "pubsub", "broker", "lock", "cache", "other")
EMAIL_CATEGORIES = ("transactional", "security", "alert", "digest", "marketing", "reminders", "product")
EMAIL_OUTCOMES = ("sent", "suppressed_undeliverable", "suppressed_preference", "failed")
BOUNCE_KINDS = ("hard", "soft", "complaint")
PUSH_OUTCOMES = ("sent", "invalid_token_removed", "failed", "rate_limited")
WEBHOOK_OUTCOMES = ("ok", "http_4xx", "http_5xx", "timeout", "blocked_ssrf", "disabled")
STORAGE_OPS = ("put", "get", "delete", "sign")
STORAGE_OUTCOMES = ("ok", "error")
STORAGE_BACKENDS = ("s3", "gridfs")
MAILBOXES = ("bounce", "support")
# Notification kinds: a test checks every kind the producers create is listed here.
NOTIFICATION_KINDS = (       # notifications.model.TYPES (a test keeps them equal)
    "reminder.due", "invite.received", "invite.accepted", "message.received", "report.ready", "insight.new",
    "system.notice", "security.alert",
)
AI_USE_CASES = ("goal_sharpening", "custom_value_ideas", "weekly_summary", "report_explanation")
AI_PROVIDERS = ("rules", "moderation", "anthropic", "openai")        # adapter.names() ⊆ this; extend with the adapter
AI_OUTCOMES = ("ok", "cache_hit", "fallback", "invalid_output", "timeout", "moderated", "quota")
AI_DIRECTIONS = ("input", "output")
FRONTEND_SOURCES = ("frontend", "backend", "worker")      # util.error_tracking.SOURCES
FRONTEND_DROPPED = ("rate_limited", "oversize", "invalid")
CSP_DIRECTIVES = (
    "default-src", "script-src", "script-src-elem", "script-src-attr", "style-src", "style-src-elem",
    "style-src-attr", "img-src", "font-src", "connect-src", "media-src", "object-src", "frame-src", "child-src",
    "worker-src", "manifest-src", "base-uri", "form-action", "frame-ancestors", "report-uri",
)
# OB-11: `analytics/events.json` events with source "server" plus the operational events that have no analytics event.
# `test_domain_event_counters` keeps this list equal to that set; client-side UI events are not counted here.
DOMAIN_EVENTS = (
    "user_signed_up", "user_logged_in", "email_verified", "value_created", "goal_created", "goal_achieved",
    "action_created", "check_in_recorded", "report_generated", "data_imported", "invite_sent", "invite_accepted",
    "subscription_started", "subscription_canceled", "survey_answered", "survey_dismissed", "experiment_exposed",
    "account_deleted", "data_exported", "support_ticket_opened",
)
OPERATIONAL_EVENTS = ("account_deleted", "data_exported", "support_ticket_opened")
CHECK_IN_STATUSES = ("done", "skipped")
SOCIAL_ACTIONS = ("invite_sent", "invite_accepted", "invite_declined", "match_computed", "message_sent",
                  "report_filed", "user_blocked", "content_filtered")
PRIVACY_KINDS = ("export", "erasure")
PRIVACY_OUTCOMES = ("completed", "failed")

LATENCY = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)
DB_LATENCY = (0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5)
AI_LATENCY = (0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10)

DEFINITIONS = (
    # --- existing metrics moved onto the helper, same names and labels (OB-02) -------------------------------------
    Metric("coresync_security_events_total", COUNTER, "coresync.security log events by name (login_failed, rate_limited, …)",
           {"event": SECURITY_EVENTS}, task="OB-02"),
    Metric("coresync_sse_connections_total", COUNTER, "SSE connection attempts by outcome",
           {"outcome": SSE_OUTCOMES}, task="OB-02"),
    Metric("coresync_sse_reconnects_total", COUNTER, "SSE streams resumed with Last-Event-ID", task="OB-02"),
    Metric("coresync_sse_events_sent_total", COUNTER, "SSE frames sent by event type", {"event": SSE_EVENTS}, task="OB-02"),
    Metric("coresync_sse_delivery_latency_seconds", HISTOGRAM, "Publish to SSE frame written", buckets=LATENCY, task="OB-02"),
    Metric("coresync_sse_streams_closed_total", COUNTER, "SSE streams ended by reason", {"reason": SSE_CLOSE_REASONS},
           task="OB-02"),
    # --- OB-03 API and auth ---------------------------------------------------------------------------------------
    Metric("coresync_http_requests_in_flight", GAUGE, "Requests being handled right now", {"service": SERVICES},
           mode="livesum", task="OB-03"),
    Metric("coresync_http_exceptions_total", COUNTER, "Unhandled exceptions turned into a 500",
           {"service": SERVICES, "exception": EXCEPTIONS}, task="OB-03"),
    Metric("coresync_rate_limit_hits_total", COUNTER, "Requests refused by a named rate limiter", {"limiter": LIMITERS},
           task="OB-03"),
    Metric("coresync_auth_attempts_total", COUNTER, "Sign-in attempts by method and outcome (trends; security events are for alerts)",
           {"method": AUTH_METHODS, "outcome": AUTH_OUTCOMES}, task="OB-03"),
    Metric("coresync_rate_limiter_fail_open_total", COUNTER, "Rate-limiter calls allowed because Redis was unreachable",
           {"op": FAIL_OPEN_OPS}, task="OB-03"),
    Metric("coresync_gunicorn_workers", GAUGE, "Configured gunicorn workers x threads", {"service": SERVICES},
           mode="max", task="OB-03"),
    Metric("coresync_gunicorn_worker_aborts_total", COUNTER, "Gunicorn workers killed after a timeout",
           {"service": SERVICES}, task="OB-03"),
    # --- OB-04 jobs and scheduler ---------------------------------------------------------------------------------
    Metric("coresync_scheduler_enqueue_failures_total", COUNTER, "Periodic ticks that could not be enqueued", task="OB-04"),
    Metric("coresync_jobs_queue_depth", GAUGE, "Dramatiq queue depth", {"queue": QUEUES, "state": QUEUE_STATES},
           mode="max", task="OB-04"),
    Metric("coresync_job_last_success_timestamp_seconds", GAUGE, "Unix time of the last successful run of a periodic job",
           {"job": PERIODIC_JOBS}, mode="max", task="OB-04"),
    Metric("coresync_job_last_duration_seconds", GAUGE, "Duration of the last successful run of a periodic job",
           {"job": PERIODIC_JOBS}, mode="max", task="OB-04"),
    Metric("coresync_scheduler_last_tick_timestamp_seconds", GAUGE, "Unix time the scheduler last enqueued a tick",
           mode="max", task="OB-04"),
    Metric("coresync_worker_heartbeat_timestamp_seconds", GAUGE, "Unix time of the last worker heartbeat job (per replica: `instance`)",
           mode="max", task="OB-04"),
    # --- OB-05 Mongo and Redis ------------------------------------------------------------------------------------
    Metric("coresync_mongo_command_duration_seconds", HISTOGRAM, "MongoDB command duration as seen by the app",
           {"command": MONGO_COMMANDS}, buckets=DB_LATENCY, task="OB-05"),
    Metric("coresync_mongo_slow_commands_total", COUNTER, "MongoDB commands slower than 100 ms",
           {"collection": COLLECTIONS}, task="OB-05"),
    Metric("coresync_mongo_command_errors_total", COUNTER, "Failed MongoDB commands",
           {"command": MONGO_COMMANDS, "code_class": MONGO_ERROR_CLASSES}, task="OB-05"),
    Metric("coresync_mongo_pool_checkout_wait_seconds", HISTOGRAM, "Time spent waiting for a pooled connection",
           buckets=DB_LATENCY, task="OB-05"),
    Metric("coresync_mongo_pool_checkout_failures_total", COUNTER, "Connection checkouts that failed",
           {"reason": POOL_FAILURES}, task="OB-05"),
    Metric("coresync_mongo_pool_checked_out", GAUGE, "Connections currently checked out of the pool", mode="livesum",
           task="OB-05"),
    Metric("coresync_redis_errors_total", COUNTER, "Redis calls that failed in the app", {"component": REDIS_COMPONENTS},
           task="OB-05"),
    # --- OB-06 delivery channels ----------------------------------------------------------------------------------
    Metric("coresync_email_total", COUNTER, "Emails by template category and outcome",
           {"category": EMAIL_CATEGORIES, "outcome": EMAIL_OUTCOMES}, task="OB-06"),
    Metric("coresync_email_bounces_total", COUNTER, "Bounces and complaints read from the mailboxes",
           {"kind": BOUNCE_KINDS}, task="OB-06"),
    Metric("coresync_email_send_duration_seconds", HISTOGRAM, "Time the mail relay took to accept a message",
           buckets=LATENCY, task="OB-06"),
    Metric("coresync_inbound_mail_last_poll_timestamp_seconds", GAUGE, "Unix time a mailbox was last read",
           {"mailbox": MAILBOXES}, mode="max", task="OB-06"),
    Metric("coresync_inbound_mail_poll_failures_total", COUNTER, "Mailbox reads that failed", {"mailbox": MAILBOXES},
           task="OB-06"),
    Metric("coresync_push_total", COUNTER, "Push notifications by outcome", {"outcome": PUSH_OUTCOMES}, task="OB-06"),
    Metric("coresync_webhook_deliveries_total", COUNTER, "Outgoing webhook deliveries by outcome",
           {"outcome": WEBHOOK_OUTCOMES}, task="OB-06"),
    Metric("coresync_storage_operations_total", COUNTER, "Object storage operations",
           {"op": STORAGE_OPS, "outcome": STORAGE_OUTCOMES, "backend": STORAGE_BACKENDS}, task="OB-06"),
    Metric("coresync_storage_operation_duration_seconds", HISTOGRAM, "Object storage operation duration",
           {"backend": STORAGE_BACKENDS}, buckets=LATENCY, task="OB-06"),
    Metric("coresync_notifications_created_total", COUNTER, "In-app notifications created by kind",
           {"kind": NOTIFICATION_KINDS}, task="OB-06"),
    # --- OB-07 AI coach -------------------------------------------------------------------------------------------
    Metric("coresync_ai_requests_total", COUNTER, "AI coach requests by use case, provider and outcome",
           {"use_case": AI_USE_CASES, "provider": AI_PROVIDERS, "outcome": AI_OUTCOMES}, task="OB-07"),
    Metric("coresync_ai_provider_duration_seconds", HISTOGRAM, "AI provider call duration", {"provider": AI_PROVIDERS},
           buckets=AI_LATENCY, task="OB-07"),
    Metric("coresync_ai_tokens_total", COUNTER, "AI tokens used", {"provider": AI_PROVIDERS, "direction": AI_DIRECTIONS},
           task="OB-07"),
    Metric("coresync_ai_cost_usd_total", COUNTER, "AI provider cost in US dollars", {"provider": AI_PROVIDERS},
           task="OB-07"),
    # --- OB-08 frontend and edge ----------------------------------------------------------------------------------
    Metric("coresync_frontend_errors_total", COUNTER, "Browser/server error reports accepted", {"source": FRONTEND_SOURCES},
           task="OB-08"),
    Metric("coresync_frontend_errors_dropped_total", COUNTER, "Error reports refused", {"reason": FRONTEND_DROPPED},
           task="OB-08"),
    Metric("coresync_csp_reports_total", COUNTER, "CSP violation reports stored", {"directive": CSP_DIRECTIVES},
           task="OB-08"),
    # --- OB-11 live business counters (aggregate only; privacy basis: docs/privacy/business-metrics.md) -------------
    Metric("coresync_domain_events_total", COUNTER, "Server-side domain events by name, counted regardless of analytics consent",
           {"event": DOMAIN_EVENTS}, task="OB-11"),
    Metric("coresync_check_ins_total", COUNTER, "Check-ins recorded by status", {"status": CHECK_IN_STATUSES}, task="OB-11"),
    Metric("coresync_social_actions_total", COUNTER, "Social actions by kind", {"action": SOCIAL_ACTIONS}, task="OB-11"),
    Metric("coresync_privacy_requests_total", COUNTER, "Data export and erasure requests by outcome",
           {"kind": PRIVACY_KINDS, "outcome": PRIVACY_OUTCOMES}, task="OB-11"),
)

BY_NAME = {m.name: m for m in DEFINITIONS}
# Metrics created by libraries or other exporters that the catalog also lists (not declared above).
EXTERNAL = (
    "coresync_http_request_duration_seconds", "coresync_http_request_total", "coresync_app_info",
    "coresync_exporter_info", "coresync_sse_open_streams", "coresync_metrics_scrape_series",
)
