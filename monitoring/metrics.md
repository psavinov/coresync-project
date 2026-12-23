# Metrics catalog

Every application metric is declared once in `backend/src/metrics/definitions.py` (name, type, labels with a **closed value list**, buckets, gauge mode). Unknown label values are counted as `other`, so user input can never create a series. The table below is generated (`make metrics-docs`) and checked by `make metrics-check`.

Conventions: namespace `coresync_`; base units in the name (`_seconds`, `_bytes`, `_ratio`); counters end in `_total`; gauges in multiprocess mode declare `multiprocess_mode`; histograms have at most 12 buckets.

Never a label: user id, e-mail, IP, token, session, request id, raw path or query string, free text, exception message, goal/value titles. `url_rule` (the Flask route template without the `/api/v1` prefix) is the only path-like label.

## Metrics

<!-- metrics:begin -->
| Metric | Type | Labels → values | Task |
|---|---|---|---|
| `coresync_app_info` | gauge | version, service | util/metrics.py |
| `coresync_exporter_info` | gauge | version | util/metrics.py |
| `coresync_http_request_duration_seconds` | histogram | service, method, status_class, url_rule | util/metrics.py |
| `coresync_http_request_total` | counter | service, method, status | util/metrics.py |
| `coresync_sse_open_streams` | gauge | — | util/metrics.py (events service) |
| `coresync_actions_by_repeat` | gauge · mode `max` | `type` (none, daily, weekly, bi-weekly, monthly, yearly) | OB-12 |
| `coresync_ai_cost_usd_total` | counter | `provider` (rules, moderation, anthropic, openai) | OB-07 |
| `coresync_ai_provider_duration_seconds` | histogram | `provider` (rules, moderation, anthropic, openai) | OB-07 |
| `coresync_ai_requests_total` | counter | `use_case` (goal_sharpening, custom_value_ideas, weekly_summary, report_explanation, reschedule, slip_risk, … (7)); `provider` (rules, moderation, anthropic, openai); `outcome` (ok, cache_hit, fallback, invalid_output, timeout, moderated, … (7)) | OB-07 |
| `coresync_ai_tokens_total` | counter | `provider` (rules, moderation, anthropic, openai); `direction` (input, output) | OB-07 |
| `coresync_alignment_score` | gauge · mode `max` | `stat` (avg, p10, p50, p90) | OB-12 |
| `coresync_auth_attempts_total` | counter | `method` (password, google, facebook, passkey, mfa_totp, mfa_recovery, … (7)); `outcome` (success, failure, throttled) | OB-03 |
| `coresync_billing_events_total` | counter | `event` (trial_started, converted, renewed, canceled, payment_failed, refunded, … (8)) | OB-13 |
| `coresync_check_ins_total` | counter | `status` (done, skipped) | OB-11 |
| `coresync_csp_reports_total` | counter | `directive` (default-src, script-src, script-src-elem, script-src-attr, style-src, style-src-elem, … (20)) | OB-08 |
| `coresync_domain_events_total` | counter | `event` (user_signed_up, user_logged_in, email_verified, value_created, goal_created, goal_achieved, … (20)) | OB-11 |
| `coresync_email_bounces_total` | counter | `kind` (hard, soft, complaint) | OB-06 |
| `coresync_email_outbox_oldest_age_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_email_outbox_pending` | gauge · mode `max` | — | OB-12 |
| `coresync_email_send_duration_seconds` | histogram | — | OB-06 |
| `coresync_email_total` | counter | `category` (transactional, security, alert, digest, marketing, reminders, … (7)); `outcome` (sent, suppressed_undeliverable, suppressed_preference, failed) | OB-06 |
| `coresync_entities` | gauge · mode `max` | `kind` (values, goals, actions, check_ins, users, reports); `state` (active, archived, open, achieved, all, total, … (7)) | OB-12 |
| `coresync_exporter_last_success_timestamp_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_exporter_query_errors_total` | counter | `query` (kpi, plan_stats, moderation, support, outbox, sessions, … (8)) | OB-12 |
| `coresync_exporter_scrape_duration_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_flags_enabled` | gauge · mode `max` | — | OB-12 |
| `coresync_frontend_errors_dropped_total` | counter | `reason` (rate_limited, oversize, invalid) | OB-08 |
| `coresync_frontend_errors_total` | counter | `source` (frontend, backend, worker) | OB-08 |
| `coresync_goal_issues` | gauge · mode `max` | `issue` (without_actions, without_targets, overdue, due_soon, stale, too_many_ongoing) | OB-12 |
| `coresync_goal_target_fill_ratio` | gauge · mode `max` | `level` (min, mid, max) | OB-12 |
| `coresync_goals_by_targets_filled` | gauge · mode `max` | `filled` (0, 1, 2, 3) | OB-12 |
| `coresync_goals_by_weight` | gauge · mode `max` | `band` (low, neutral, high) | OB-12 |
| `coresync_gunicorn_worker_aborts_total` | counter | `service` (api, events, worker, scheduler) | OB-03 |
| `coresync_gunicorn_workers` | gauge · mode `max` | `service` (api, events, worker, scheduler) | OB-03 |
| `coresync_http_exceptions_total` | counter | `service` (api, events, worker, scheduler); `exception` (ValueError, KeyError, TypeError, AttributeError, IndexError, RuntimeError, … (28)) | OB-03 |
| `coresync_http_requests_in_flight` | gauge · mode `livesum` | `service` (api, events, worker, scheduler) | OB-03 |
| `coresync_inbound_mail_last_poll_timestamp_seconds` | gauge · mode `max` | `mailbox` (bounce, support) | OB-06 |
| `coresync_inbound_mail_poll_failures_total` | counter | `mailbox` (bounce, support) | OB-06 |
| `coresync_job_last_duration_seconds` | gauge · mode `max` | `job` (worker_heartbeat, purge_archived, check_consistency, read_bounce_mailbox, read_support_mailbox, recompute_due_profiles, … (30)) | OB-04 |
| `coresync_job_last_success_timestamp_seconds` | gauge · mode `max` | `job` (worker_heartbeat, purge_archived, check_consistency, read_bounce_mailbox, read_support_mailbox, recompute_due_profiles, … (30)) | OB-04 |
| `coresync_jobs_queue_depth` | gauge · mode `max` | `queue` (default, email, analytics, webhooks, billing); `state` (ready, delayed, dead) | OB-04 |
| `coresync_kpi` | gauge · mode `max` | `kpi` (north_star_users_7d, dau, wau, mau, stickiness_ratio, check_ins_per_wau, … (22)) | OB-12 |
| `coresync_kpi_as_of_timestamp_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_moderation_oldest_open_age_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_moderation_reports_open` | gauge · mode `max` | — | OB-12 |
| `coresync_mongo_command_duration_seconds` | histogram | `command` (find, aggregate, insert, update, delete, findAndModify, … (8)) | OB-05 |
| `coresync_mongo_command_errors_total` | counter | `command` (find, aggregate, insert, update, delete, findAndModify, … (8)); `code_class` (timeout, duplicate_key, not_primary, other) | OB-05 |
| `coresync_mongo_pool_checked_out` | gauge · mode `livesum` | — | OB-05 |
| `coresync_mongo_pool_checkout_failures_total` | counter | `reason` (timeout, connection_error) | OB-05 |
| `coresync_mongo_pool_checkout_wait_seconds` | histogram | — | OB-05 |
| `coresync_mongo_slow_commands_total` | counter | `collection` (abuse_reports, ai_cache, ai_priors, blocks, calendar_feeds, contacts, … (65)) | OB-05 |
| `coresync_mrr` | gauge · mode `max` | `currency` (eur, usd) | OB-12 |
| `coresync_notifications_created_total` | counter | `kind` (reminder.due, invite.received, invite.accepted, message.received, report.ready, insight.new, … (8)) | OB-06 |
| `coresync_per_user_entities` | gauge · mode `max` | `kind` (values, goals, actions); `stat` (avg, p50, p90) | OB-12 |
| `coresync_plan_follow_through_ratio` | gauge · mode `max` | `stat` (avg, p50) | OB-12 |
| `coresync_plan_stats_as_of_timestamp_seconds` | gauge · mode `max` | — | OB-12 |
| `coresync_privacy_requests_total` | counter | `kind` (export, erasure); `outcome` (completed, failed) | OB-11 |
| `coresync_push_total` | counter | `outcome` (sent, invalid_token_removed, failed, rate_limited) | OB-06 |
| `coresync_rate_limit_hits_total` | counter | `limiter` (admin, ai, app_config, auth_token, auth_token_revoke, avatar_confirm, … (77)) | OB-03 |
| `coresync_rate_limiter_fail_open_total` | counter | `op` (check, reset) | OB-03 |
| `coresync_redis_errors_total` | counter | `component` (rate_limit, pubsub, broker, lock, cache, other) | OB-05 |
| `coresync_scheduler_enqueue_failures_total` | counter | — | OB-04 |
| `coresync_scheduler_last_tick_timestamp_seconds` | gauge · mode `max` | — | OB-04 |
| `coresync_security_events_total` | counter | `event` (account_deleted, admin_denied, authz_denied, email_change_confirmed, email_change_requested, email_change_reverted, … (32)) | OB-02 |
| `coresync_sessions_active` | gauge · mode `max` | — | OB-12 |
| `coresync_social_actions_total` | counter | `action` (invite_sent, invite_accepted, invite_declined, match_computed, message_sent, report_filed, … (8)) | OB-11 |
| `coresync_social_stock` | gauge · mode `max` | `state` (invites_pending, connections, conversations_active) | OB-12 |
| `coresync_sse_connections_total` | counter | `outcome` (opened, unauthorized, rejected) | OB-02 |
| `coresync_sse_delivery_latency_seconds` | histogram | — | OB-02 |
| `coresync_sse_events_sent_total` | counter | `event` (notification.created, unread.count, stream.closed, notification.read, notification.read_all, notification.cleared, … (10)) | OB-02 |
| `coresync_sse_reconnects_total` | counter | — | OB-02 |
| `coresync_sse_streams_closed_total` | counter | `reason` (client_gone, replaced, revoked, reauth, shutdown) | OB-02 |
| `coresync_storage_operation_duration_seconds` | histogram | `backend` (s3, gridfs) | OB-06 |
| `coresync_storage_operations_total` | counter | `op` (put, get, delete, sign); `outcome` (ok, error); `backend` (s3, gridfs) | OB-06 |
| `coresync_subscriptions` | gauge · mode `max` | `plan` (free, plus, pro, team); `state` (trialing, active, past_due, canceled) | OB-12 |
| `coresync_support_tickets_oldest_open_age_seconds` | gauge · mode `max` | `type` (feedback, bug, feature, support) | OB-12 |
| `coresync_support_tickets_open` | gauge · mode `max` | `type` (feedback, bug, feature, support) | OB-12 |
| `coresync_users_by_language` | gauge · mode `max` | `language` (en, ru, es) | OB-12 |
| `coresync_users_by_state` | gauge · mode `max` | `state` (active_30d, dormant, unverified, email_undeliverable) | OB-12 |
| `coresync_users_by_structure` | gauge · mode `max` | `stage` (no_values, values_only, goals_no_actions, active_plan) | OB-12 |
| `coresync_users_with_insight` | gauge · mode `max` | `code` (VALUES_WITHOUT_GOALS, GOALS_WITHOUT_TARGETS, GOALS_OVERDUE, GOALS_NO_ACTIONS, GOALS_STALE, GOALS_DUE_SOON, … (9)) | OB-12 |
| `coresync_value_status` | gauge · mode `max` | `status` (none, aligned, needs_attention, over_invested) | OB-12 |
| `coresync_web_vitals_cls` | histogram | `route_group` (landing, today, values, goal, report, review, … (12)) | OB-22 |
| `coresync_web_vitals_rejected_total` | counter | `reason` (schema, size, rate_limited) | OB-22 |
| `coresync_web_vitals_seconds` | histogram | `metric` (LCP, INP, TTFB); `route_group` (landing, today, values, goal, report, review, … (12)) | OB-22 |
| `coresync_webhook_deliveries_total` | counter | `outcome` (ok, http_4xx, http_5xx, timeout, blocked_ssrf, disabled) | OB-06 |
| `coresync_worker_heartbeat_timestamp_seconds` | gauge · mode `max` | — | OB-04 |
<!-- metrics:end -->

## Where each process exposes them

| Process | Endpoint | Scrape job | Notes |
|---|---|---|---|
| api (gunicorn, 2 workers) | `GET /metrics` on :8000 | `api` | multiprocess directory `PROMETHEUS_MULTIPROC_DIR` |
| events (gunicorn gevent) | `GET /metrics` on :8001 | `events` | SSE metrics |
| worker (dramatiq) | `:9191` | `worker` | dramatiq's own `dramatiq_*` plus `coresync_job_*`, `coresync_jobs_queue_depth`, mail/AI/storage counters recorded by jobs |
| scheduler | `:9194` | `scheduler` | `coresync_scheduler_*` |
| blackbox_exporter | `:9115` | `blackbox` | `probe_*` for the proxy, SPA, API, TLS certificate, SMTP/IMAP |
| node_exporter, cAdvisor | `:9100`, `:8080` | `node`, `cadvisor` | host and container resources, backup freshness (textfile). SF-045: cAdvisor has no Docker socket and no host root filesystem; it gets container names from `docker-socket-proxy` (read-only GETs, internal network). Per-container network metrics are off. node_exporter mounts `/` read-only as `nobody` without capabilities, so it reads only world-readable files (keep `secrets/` at 0700) |
| mongodb_exporter, redis_exporter | `:9216`, `:9121` | `mongo`, `redis` | server-side view of the data stores |
| business exporter (`python -m metrics_exporter`) | `GET /metrics` on :9192 (bearer `METRICS_TOKEN` outside dev mode) | `business`, every 60 s | metrics with task OB-12: daily KPIs, stocks, plan statistics; own read-only Mongo user |

## Notes per area

- **Auth** (`coresync_auth_attempts_total`) is for trends; `coresync_security_events_total` is the alert source. A login with two-step verification counts once, as the second step (`mfa_totp` / `mfa_recovery`).
- **Push** (`coresync_push_total`) counts one outcome per browser and attempt in `web_push/service.py:send`; `invalid_token_removed` covers subscriptions the push service reports gone and those made for an earlier server key. Later senders (FCM, APNs) must count here too.
- **AI** (`coresync_ai_*`): provider `rules` costs nothing; tokens and cost stay at zero until an LLM adapter reports `last_usage` (see `ai/service.py:record_usage`). Prices come from the `ai_price_per_mtok` setting.
- **Mongo** slow commands are counted by the always-on driver listener (> 100 ms); the Mongo profiler stays off.
- **Revenue** (OB-13): `coresync_subscriptions{plan,state}`, `coresync_mrr{currency}` (minor units) and
  `coresync_billing_events_total{event}` are declared ahead of plan 10 (billing). The exporter's `billing` query reads the
  view `metrics_view_billing` (plan, state, currency, mrr; plan 10 creates it) and returns nothing while it doesn't exist,
  so the series are absent today. Counters are incremented only after a payment-provider webhook signature is verified;
  amounts and customer ids are never labels. Churn, trial→paid and ARPU are queries, not metrics:
  churn = `increase(coresync_billing_events_total{event="canceled"}[30d]) / sum(coresync_subscriptions{state="active"} offset 30d)`,
  trial→paid = `increase(...{event="converted"}[30d]) / increase(...{event="trial_started"}[30d])`,
  ARPU = `sum(coresync_mrr) / sum(coresync_subscriptions{state="active"})`.
- **Business exporter** (OB-12, privacy rules `docs/privacy/business-metrics.md`): its metrics have scope `exporter` in
  `definitions.py`, so app processes never create them. Every value passes the k-anonymity floor
  (`metrics_exporter/privacy.py`): ratios, means and percentiles need ≥ 5 contributing users, breakdown buckets with
  1–4 users are absent (with complementary suppression), zeros and whole-population totals are shown.
  Refresh cadence: `coresync_kpi*` copy `metrics_daily` (last complete UTC day, changes nightly; cohort rates pooled
  over 7 cohort days, NPS/CSAT over 7 days of answers); `coresync_entities`, `coresync_users_by_*`,
  `coresync_social_stock` and all plan statistics come from the hourly `aggregate_plan_stats` job
  (`coresync_plan_stats_as_of_timestamp_seconds`); moderation, support, outbox, sessions and flags are
  live (60 s cache). A failed query is counted in `coresync_exporter_query_errors_total{query}` and its metrics are
  absent for that scrape, never stale. Support tickets have no priority, so the backlog is split by `type`.
  The privacy-request age gauges of the catalog aren't built: export and erasure run synchronously in the request,
  so nothing is ever pending (failures: `coresync_privacy_requests_total{outcome="failed"}`).

## Periodic jobs: expected interval

Input for the `JobOverdue` alert (OB-14). Alert threshold: three missed runs, or 3 h for the daily jobs.

| Job | Schedule (UTC) | Expected interval |
|---|---|---|
| `worker_heartbeat`, `read_bounce_mailbox`, `read_support_mailbox`, `dispatch_weekly_reports`, `dispatch_digests` | every 5 min | 5 min |
| `recompute_due_profiles`, `recompute_due_matches`, `send_due_reminders`, `route_notifications`, `dispatch_morning_summaries`, `sweep_webhook_deliveries` | every minute | 1 min |
| `expire_social_invites` | every 15 min | 15 min |
| `refresh_suggestion_embeddings`, `aggregate_metrics_today`, `aggregate_plan_stats` | hourly (:20, :05, :35) | 1 h |
| `purge_archived`, `recompute_all_profiles`, `recompute_active_matches`, `purge_social_messages`, `sync_weekly_report_schedules`, `sync_digest_schedules`, `sync_morning_summary_schedules`, `apply_retention`, `apply_report_retention`, `update_suggestion_popularity`, `aggregate_metrics_daily` | daily | 24 h |
