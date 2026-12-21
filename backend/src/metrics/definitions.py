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
    scope: str = "app"                            # "app": created by metrics.bind(); "exporter": business exporter only


# --- label value lists (closed; each new value needs a catalog line) --------------------------------------------------
SECURITY_EVENTS = (
    "account_deleted", "admin_denied", "authz_denied", "email_change_confirmed", "email_change_requested",
    "email_change_reverted", "feature_denied", "limit_reached", "login_failed", "login_mfa_required",
    "login_succeeded", "login_throttled", "mfa_disabled", "mfa_enabled", "mfa_recovery_codes_regenerated",
    "mfa_throttled", "passkey_added", "passkey_register_failed", "passkey_removed", "password_changed",
    "password_reset_completed", "password_reset_requested", "rate_limited", "reauth_failed", "reauth_required",
    "reauth_succeeded", "refresh_token_reused", "session_revoked", "sessions_revoked_all", "staff_role_granted",
    "staff_mfa_reset", "staff_sessions_ended",
)
SSE_OUTCOMES = ("opened", "unauthorized", "rejected")
SSE_EVENTS = (        # frame types: notifications.service CONTROL_EVENTS + the ones events/blueprint.py writes itself
    "notification.created", "unread.count", "stream.closed", "notification.read", "notification.read_all",
    "notification.cleared", "session.revoked", "session.reauth", "chat.message", "chat.read",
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
    "avatar_upload", "billing_checkout", "billing_plans", "billing_portal", "billing_webhook", "calendar_feed", "challenge", "change_password", "check_ins", "client_errors", "client_events",
    "consents", "csp_reports", "data_export", "delete_account", "device_register", "email_change",
    "email_change_cancel", "email_change_confirm", "experiment_exposure", "forgot_account", "forgot_password",
    "google", "import_commit", "import_preview", "login", "login_account", "mfa", "mfa_disable", "mfa_enable",
    "mfa_login", "mfa_recovery_codes", "mfa_setup", "passkey_delete", "passkey_login", "passkey_login_options",
    "passkey_options", "passkey_register", "passkey_rename", "place", "places", "profile_preview", "profile_update",
    "quick_add", "reauth", "refresh", "report_simulate", "report_snapshot", "reset_check", "reset_password", "signup", "social_block", "social_contact_remove",
    "social_eligibility", "social_invite", "social_invite_respond", "social_message", "social_report",
    "storage_get", "storage_put", "suggestion_events", "support_ticket", "survey", "telemetry_vitals", "ui_hints",
    "verify_email", "verify_email_resend", "webhook_redeliver", "webhook_test", "webhook_write",
)
AUTH_METHODS = ("password", "google", "facebook", "passkey", "mfa_totp", "mfa_recovery", "magic_link")
AUTH_OUTCOMES = ("success", "failure", "throttled")
FAIL_OPEN_OPS = ("check", "reset")
QUEUES = ("default", "email", "analytics", "webhooks", "billing")
QUEUE_STATES = ("ready", "delayed", "dead")
# Periodic jobs = actor names in jobs/scheduler.py PERIODIC_JOBS (a test keeps this list complete).
PERIODIC_JOBS = (
    "worker_heartbeat", "purge_archived", "check_consistency", "read_bounce_mailbox", "read_support_mailbox", "recompute_due_profiles",
    "recompute_all_profiles", "recompute_due_matches", "recompute_active_matches", "expire_social_invites",
    "purge_social_messages", "send_due_reminders", "route_notifications", "dispatch_weekly_reports",
    "sync_weekly_report_schedules", "dispatch_digests", "sync_digest_schedules", "dispatch_morning_summaries",
    "sync_morning_summary_schedules", "apply_retention", "apply_report_retention", "update_suggestion_popularity",
    "refresh_suggestion_embeddings", "aggregate_metrics_daily", "aggregate_metrics_today",
    "sweep_webhook_deliveries", "aggregate_plan_stats", "sweep_billing_events", "reconcile_billing",
    "refresh_slip_risk_priors",
)
MONGO_COMMANDS = ("find", "aggregate", "insert", "update", "delete", "findAndModify", "count", "other")
MONGO_ERROR_CLASSES = ("timeout", "duplicate_key", "not_primary", "other")
COLLECTIONS = (
    "abuse_reports", "ai_cache", "ai_priors", "blocks", "calendar_feeds", "contacts", "cooldowns", "devices", "idempotency_keys",
    "webhook_deliveries", "webhooks", "billing_customers", "subscriptions", "billing_events", "trial_claims",
    "action_logs", "action_templates", "actions", "altcha_used", "analytics_salts", "audit_log", "consents",
    "content_fingerprints", "conversations", "csp_reports", "deliveries", "digests", "email_tokens", "entity_changes",
    "error_events", "events", "flag_settings", "flags", "goal_templates", "goals", "insight_dismissals", "invites",
    "job_runs", "login_devices", "match_candidates", "messages", "metrics_daily", "notifications", "passkeys",
    "plan_stats",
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
AI_USE_CASES = ("goal_sharpening", "custom_value_ideas", "weekly_summary", "report_explanation", "reschedule",
                "slip_risk", "reflection_prompt")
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
# OB-22 web vitals beacon. Route groups = SPA sections (frontend/coresync/src/util/webVitals.js ROUTE_GROUPS; a test
# keeps them equal). Buckets contain the Core Web Vitals "good" / "poor" thresholds of each metric.
WEB_VITALS_TIMED = ("LCP", "INP", "TTFB")
WEB_VITALS_ROUTE_GROUPS = ("landing", "today", "values", "goal", "report", "review", "map", "community", "welcome",
                           "settings", "info", "admin")
WEB_VITALS_REJECTED = ("schema", "size", "rate_limited")
WEB_VITALS_SECONDS = (0.1, 0.2, 0.5, 0.8, 1.8, 2.5, 4, 8)     # INP 0.2/0.5 · TTFB 0.8/1.8 · LCP 2.5/4
WEB_VITALS_CLS = (0.05, 0.1, 0.15, 0.25, 0.5)                   # CLS 0.1/0.25 (unitless)
# OB-11: `analytics/events.json` events with source "server" plus the operational events that have no analytics event.
# `test_domain_event_counters` keeps this list equal to that set; client-side UI events are not counted here.
DOMAIN_EVENTS = (
    "user_signed_up", "user_logged_in", "email_verified", "value_created", "goal_created", "goal_achieved",
    "action_created", "check_in_recorded", "report_generated", "data_imported", "invite_sent", "invite_accepted",
    "subscription_started", "subscription_canceled", "survey_answered", "survey_dismissed", "experiment_exposed",
    "account_deleted", "data_exported", "support_ticket_opened", "quick_add_drafted",
)
OPERATIONAL_EVENTS = ("account_deleted", "data_exported", "support_ticket_opened")
CHECK_IN_STATUSES = ("done", "skipped")
SOCIAL_ACTIONS = ("invite_sent", "invite_accepted", "invite_declined", "match_computed", "message_sent",
                  "report_filed", "user_blocked", "content_filtered")
PRIVACY_KINDS = ("export", "erasure")
PRIVACY_OUTCOMES = ("completed", "failed")
# OB-12 business exporter (metrics_exporter/, privacy rules: docs/privacy/business-metrics.md). These metrics have
# scope "exporter": the exporter serves them from its own collector, so app processes never create them.
FUNNEL_STEPS = ("email_verified", "value_created", "goal_created", "action_created", "check_in_done")
KPIS = (
    "north_star_users_7d", "dau", "wau", "mau", "stickiness_ratio", "check_ins_per_wau", "follow_through_rate_7d",
    "goals_achieved", "signups", "activation_rate", "retention_d1", "retention_d7", "retention_d30",
    *(f"funnel_{step}_rate" for step in FUNNEL_STEPS),
    "nps_score", "csat_mean", "ai_acceptance_rate_7d", "ai_helpful_rate_7d",
)
ENTITY_KINDS = ("values", "goals", "actions", "check_ins", "users", "reports")
ENTITY_STATES = ("active", "archived", "open", "achieved", "all", "total", "verified")
USER_STATES = ("active_30d", "dormant", "unverified", "email_undeliverable")
LANGUAGES = ("en", "ru", "es")                      # db.model.types.Language (a test keeps them equal)
SOCIAL_STOCK = ("invites_pending", "connections", "conversations_active")
TICKET_TYPES = ("feedback", "bug", "feature", "support")    # support.service.TYPES (a test keeps them equal)
TARGET_LEVELS = ("min", "mid", "max")
TARGETS_FILLED = ("0", "1", "2", "3")
GOAL_ISSUES = ("without_actions", "without_targets", "overdue", "due_soon", "stale", "too_many_ongoing")
INSIGHT_CODES = ("VALUES_WITHOUT_GOALS", "GOALS_WITHOUT_TARGETS", "GOALS_OVERDUE", "GOALS_NO_ACTIONS", "GOALS_STALE",
                 "GOALS_DUE_SOON", "ACTION_NEVER_DONE", "FOCUS", "WINS")  # report.rules.SEVERITY (a test keeps them equal)
PLAN_STAGES = ("no_values", "values_only", "goals_no_actions", "active_plan")
PLAN_KINDS = ("values", "goals", "actions")
PER_USER_STATS = ("avg", "p50", "p90")
WEIGHT_BANDS = ("low", "neutral", "high")
REPEAT_TYPES = ("none", "daily", "weekly", "bi-weekly", "monthly", "yearly")   # none + db.model.types.REPEAT_RULES
SCORE_STATS = ("avg", "p10", "p50", "p90")
VALUE_STATUSES = ("none", "aligned", "needs_attention", "over_invested")    # report.engine STATUS_*
FOLLOW_THROUGH_STATS = ("avg", "p50")
EXPORTER_QUERIES = ("kpi", "plan_stats", "moderation", "support", "outbox", "sessions", "experiments", "flags", "billing")
# OB-13 revenue (designed ahead of plan 10: today the backend has no billing code, so the series stay absent).
BILLING_PLANS = ("free", "plus", "pro", "team")
SUBSCRIPTION_STATES = ("trialing", "active", "past_due", "canceled")
CURRENCIES = ("eur", "usd")
BILLING_EVENTS = ("trial_started", "converted", "renewed", "canceled", "payment_failed", "refunded",
                  "dunning_recovered", "plan_changed")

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
    # --- OB-22 web vitals beacon (consent-only, POST /api/v1/telemetry/vitals) ------------------------------------
    Metric("coresync_web_vitals_seconds", HISTOGRAM, "Real-user LCP, INP and TTFB from the SPA beacon, by SPA section",
           {"metric": WEB_VITALS_TIMED, "route_group": WEB_VITALS_ROUTE_GROUPS}, buckets=WEB_VITALS_SECONDS, task="OB-22"),
    Metric("coresync_web_vitals_cls", HISTOGRAM, "Real-user cumulative layout shift (unitless) from the SPA beacon, by SPA section",
           {"route_group": WEB_VITALS_ROUTE_GROUPS}, buckets=WEB_VITALS_CLS, task="OB-22"),
    Metric("coresync_web_vitals_rejected_total", COUNTER, "Web vitals beacons refused (nothing observed)",
           {"reason": WEB_VITALS_REJECTED}, task="OB-22"),
    # --- OB-11 live business counters (aggregate only; privacy basis: docs/privacy/business-metrics.md) -------------
    Metric("coresync_domain_events_total", COUNTER, "Server-side domain events by name, counted regardless of analytics consent",
           {"event": DOMAIN_EVENTS}, task="OB-11"),
    Metric("coresync_check_ins_total", COUNTER, "Check-ins recorded by status", {"status": CHECK_IN_STATUSES}, task="OB-11"),
    Metric("coresync_social_actions_total", COUNTER, "Social actions by kind", {"action": SOCIAL_ACTIONS}, task="OB-11"),
    Metric("coresync_privacy_requests_total", COUNTER, "Data export and erasure requests by outcome",
           {"kind": PRIVACY_KINDS, "outcome": PRIVACY_OUTCOMES}, task="OB-11"),
    # --- OB-13 revenue (incremented by plan 10's webhook handlers after signature verification; none exists yet) ----
    Metric("coresync_billing_events_total", COUNTER, "Billing lifecycle events by kind (never labelled by amount or customer)",
           {"event": BILLING_EVENTS}, task="OB-13"),
)


def _exporter(name, kind, help, labels=None):
    return Metric(name, kind, help, labels or {}, mode="max" if kind == GAUGE else "", task="OB-12", scope="exporter")


# --- OB-12 business exporter: stocks, daily KPIs, plan structure (k >= 5 enforced by metrics_exporter.privacy) -----
EXPORTER_DEFINITIONS = (
    _exporter("coresync_kpi", GAUGE, "Product KPI of the last complete UTC day (metrics_daily; cohort rates pooled over 7 cohort days)",
              {"kpi": KPIS}),
    _exporter("coresync_kpi_as_of_timestamp_seconds", GAUGE, "Start of the UTC day coresync_kpi describes"),
    _exporter("coresync_entities", GAUGE, "Stored records by kind and state (hourly, plan_stats)",
              {"kind": ENTITY_KINDS, "state": ENTITY_STATES}),
    _exporter("coresync_users_by_state", GAUGE, "Users by account state (hourly; buckets under 5 users absent)",
              {"state": USER_STATES}),
    _exporter("coresync_users_by_language", GAUGE, "Users by interface language (hourly; buckets under 5 users absent)",
              {"language": LANGUAGES}),
    _exporter("coresync_social_stock", GAUGE, "Pending invites, active connections, conversations with a message in 30 days (hourly)",
              {"state": SOCIAL_STOCK}),
    _exporter("coresync_moderation_reports_open", GAUGE, "Abuse reports open or under review"),
    _exporter("coresync_moderation_oldest_open_age_seconds", GAUGE, "Age of the oldest open abuse report"),
    _exporter("coresync_support_tickets_open", GAUGE, "Support tickets waiting for staff (status open) by type",
              {"type": TICKET_TYPES}),
    _exporter("coresync_support_tickets_oldest_open_age_seconds", GAUGE, "Age of the oldest open support ticket by type",
              {"type": TICKET_TYPES}),
    _exporter("coresync_email_outbox_pending", GAUGE, "Email deliveries not yet sent (pending, sending, failed and retrying)"),
    _exporter("coresync_email_outbox_oldest_age_seconds", GAUGE, "Age of the oldest email delivery not yet sent"),
    _exporter("coresync_sessions_active", GAUGE, "Refresh sessions that have not expired"),
    _exporter("coresync_experiments_running", GAUGE, "Experiments with status running"),
    _exporter("coresync_flags_enabled", GAUGE, "Feature flags whose master switch is on"),
    _exporter("coresync_goal_target_fill_ratio", GAUGE, "Share of open goals with the min / mid / max target set",
              {"level": TARGET_LEVELS}),
    _exporter("coresync_goals_by_targets_filled", GAUGE, "Open goals by how many of min / mid / max are set",
              {"filled": TARGETS_FILLED}),
    _exporter("coresync_goal_issues", GAUGE, "Open goals with a report issue (report.insights definitions)",
              {"issue": GOAL_ISSUES}),
    _exporter("coresync_users_with_insight", GAUGE, "Users who currently have the report insight", {"code": INSIGHT_CODES}),
    _exporter("coresync_users_by_structure", GAUGE, "Users by how far their plan got", {"stage": PLAN_STAGES}),
    _exporter("coresync_per_user_entities", GAUGE, "Active values / goals / actions per user, over users with at least one",
              {"kind": PLAN_KINDS, "stat": PER_USER_STATS}),
    _exporter("coresync_goals_by_weight", GAUGE, "Open goals by weight band (low <= 2, neutral 3, high >= 4)",
              {"band": WEIGHT_BANDS}),
    _exporter("coresync_actions_by_repeat", GAUGE, "Active actions by repeat rule", {"type": REPEAT_TYPES}),
    _exporter("coresync_alignment_score", GAUGE, "Report alignment score (0-100) over users with a report in 35 days",
              {"stat": SCORE_STATS}),
    _exporter("coresync_value_status", GAUGE, "Share of (user, value) pairs by report value status", {"status": VALUE_STATUSES}),
    _exporter("coresync_plan_follow_through_ratio", GAUGE, "Report 28-day follow-through (done / expected) per user",
              {"stat": FOLLOW_THROUGH_STATS}),
    _exporter("coresync_plan_stats_as_of_timestamp_seconds", GAUGE, "When the plan_stats document was computed"),
    _exporter("coresync_subscriptions", GAUGE, "Subscriptions by plan and state (OB-13; absent until billing exists)",
              {"plan": BILLING_PLANS, "state": SUBSCRIPTION_STATES}),
    _exporter("coresync_mrr", GAUGE, "Monthly recurring revenue in minor currency units (OB-13; absent until billing exists)",
              {"currency": CURRENCIES}),
    _exporter("coresync_exporter_scrape_duration_seconds", GAUGE, "Time the last collection of all exporter queries took"),
    _exporter("coresync_exporter_last_success_timestamp_seconds", GAUGE, "Unix time of the last collection without a query error"),
    _exporter("coresync_exporter_query_errors_total", COUNTER, "Exporter queries that failed or timed out",
              {"query": EXPORTER_QUERIES}),
)
DEFINITIONS = DEFINITIONS + EXPORTER_DEFINITIONS

BY_NAME = {m.name: m for m in DEFINITIONS}
# Metrics created by libraries or other exporters that the catalog also lists (not declared above).
EXTERNAL = (
    "coresync_http_request_duration_seconds", "coresync_http_request_total", "coresync_app_info",
    "coresync_exporter_info", "coresync_sse_open_streams", "coresync_metrics_scrape_series",
)
