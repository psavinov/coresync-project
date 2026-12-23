# Metrics catalog: what exists, what we add, and the cardinality budget

Reference for every task in this plan. Updated by each task at step 5; after OB-21 the living copy is `docs/observability/metrics.md` (in the repo, tracked).
Snapshot of the code: (`util/metrics.py`, `events/metrics.py`, `jobs/runtime.py`, `monitoring/`). **Implemented (OB-01…OB-09):** the tracked, generated catalog is `docs/observability/metrics.md` (from `backend/src/metrics/definitions.py`, checked by `make metrics-check`); measured numbers: `docs/observability/baseline.md`. This file keeps the design and the later tasks.

## 1. What exists today

### Technical

| Metric | Type | Labels | Source | Used by |
|--------|------|--------|--------|---------|
| `coresync_http_request_duration_seconds` | histogram | `service` (api/events), `method`, `status`, `url_rule` | prometheus-flask-exporter, gunicorn multiprocess | overview dashboard, `ServerErrors`, `UnauthorizedSurge` |
| `coresync_http_request_total` | counter | same | same | alerts |
| `coresync_app_info` | gauge | `version`, `service` | `util/metrics.py` | — (no panel shows the release) |
| `coresync_security_events_total` | counter | `event` (login_failed, rate_limited, authz_denied, admin_denied, staff_role_granted, …) | `util/logging_setup.py` | 6 security alerts |
| `coresync_sse_connections_total` / `_reconnects_total` / `_events_sent_total` / `_streams_closed_total` / `_delivery_latency_seconds` / `_open_streams` | counters, histogram, gauge | `outcome`, `event`, `reason` | `events/metrics.py` | overview dashboard (no alert) |
| `dramatiq_messages_total`, `_message_errors_total`, `_message_retries_total`, `_message_duration_milliseconds`, `_messages_inprogress`, `_messages_delayed_total` … | counters, histogram, gauges | `queue_name`, `actor_name` | dramatiq Prometheus middleware (:9191) | overview dashboard, `JobFailures` |
| `up` | gauge | `job`, `instance` | Prometheus | `TargetDown` |

Prometheus 3.5 (7-day retention, 10 s scrape), Alertmanager 0.28 (mail to Mailpit locally), Grafana 12.1 with **one** dashboard (`coresync-overview`, 3 rows, 17 panels), 10 alert rules (`monitoring/alerts.yml`, promtool-tested). All behind compose profile `monitoring`; **no Grafana/Prometheus in `docker-compose.prod.yml`**; Grafana runs with anonymous Viewer and a default admin password. Prometheus scrapes only api, events, worker and itself (**Alertmanager isn't scraped**).

Facts checked against the code: 4 job queues (`default`, `email`, `analytics`, `webhooks`), 25 periodic jobs in `PERIODIC_JOBS`, one AI provider registered (`rules`), the rate limiter fails open when Redis is down, refresh-token reuse is logged but isn't a security event.

### Business (already collected, not visible in Prometheus)

| Data | Where | Reachable by admins |
|------|-------|---------------------|
| `metrics_daily` (DAU/WAU/MAU, north star = follow-through users 7 d, check-ins per WAU, follow-through rate, activation 24 h, retention D1/D7/D30, funnel, NPS/CSAT, AI draft acceptance/helpful rate, subscription events) | Mongo, recomputed nightly + hourly by `jobs/analytics.py` from consented `events` | `/admin/kpis` page + CSV, optional Metabase |
| Raw `events` (29 allowlisted names, `analytics/events.json`) | Mongo, pseudonymous actors | Metabase only |
| `error_events`, `csp_reports`, `support_tickets`, `deliveries`, `audit_log`, `reports` (moderation) | Mongo | admin API pages, no trend |

### Gaps found (what an admin can't see today)

1. **Jobs:** no queue depth / dead-letter count, no "periodic job didn't run" signal (only `worker_heartbeats` in Mongo), no per-job last-success. Beta-readiness BR-04 asks for a backlog alert; none exists.
2. **Data stores:** nothing about Mongo (latency, connections, replication lag, disk, slow ops) or Redis (memory, evictions, clients, `noeviction` headroom).
3. **Delivery:** email sent/suppressed/bounced/complained, push, webhooks, inbound support mailbox, S3/GridFS storage: no counters at all.
4. **AI coach:** provider latency, fallbacks, invalid output, cache hit rate, tokens and cost (needed for BR-13 caps).
5. **Domain/business:** the KPIs live only in Mongo; no live counters (sign-ups, check-ins, invites, matches), no stock gauges (users, open reports, support backlog, erasure age).
6. **Edge and host:** no TLS-expiry or external probe, no container CPU/memory/restarts, no disk, no backup freshness.
7. **Frontend:** `error_events` and `csp_reports` aren't metrics; no web vitals (closed by OB-08 and OB-22).
8. **API detail:** no in-flight gauge, no exception counter, no per-limiter rate-limit counter, no auth success by method; the latency histogram carries `status` × `url_rule` × 229 routes (see §3: needs measuring and tuning).
9. **Platform of dashboards:** one dashboard mixing API, jobs and SSE; no folders, no business view, no alert view, anonymous access in the only deployment.
10. **Silent degradation:** paths that fail open or degrade without a signal: the rate limiter allows everything when Redis is down, the SSE fan-out and scheduler lock depend on Redis, gunicorn worker timeouts kill requests outside the Flask metrics, Mongo pool exhaustion looks like latency, refresh-token reuse (stolen token) is only a log line, an OOM-killed container just restarts, clock drift breaks TOTP/JWT unnoticed, Alertmanager failing to send mail isn't monitored.
11. **Billing:** the backend has no billing code yet (plan 10 not built), so revenue metrics are designed (OB-13) but can't be implemented.

## 2. What we add

Conventions (enforced by OB-02): namespace `coresync_`, base units in the name (`_seconds`, `_bytes`, `_ratio` 0–1), counters end in `_total`, past-tense event counters, **every label has a closed value set defined once in code** (an `Enum`/tuple next to the metric), gauges in multiprocess mode always declare `multiprocess_mode`.

Series figures are per scraped process type (one `api`, one `events`, one `worker`) and exclude `_bucket` multiplication unless stated; the total in §3 sums them.

### 2.1 Technical (instrumented in the app, OB-03…OB-09)

| Metric | Type | Labels → values | Series | Task |
|--------|------|-----------------|-------:|------|
| `coresync_http_request_duration_seconds` (retuned) | histogram | `service`, `method`, `status_class` (2xx/3xx/4xx/5xx), `url_rule` (route without `/api/v1`); buckets 0.01…10 s (10 + Inf). **Measured:** 205 route×method × 14 series = 2 870 for one class, ≈ 5 700 for two, ≈ 8 600 for three (13 per series in gunicorn multiprocess) | ≤ 6 000 typical, ≤ 8 600 worst | OB-03 ✅ |
| `coresync_http_request_total` (kept, exact `status`) | counter | `service`, `method`, `status` (no `url_rule`: it never had one) | ≤ 60 | OB-03 ✅ |
| `coresync_http_requests_in_flight` | gauge (livesum) | `service` | 2 | OB-03 |
| `coresync_http_exceptions_total` | counter | `service`, `exception` (unhandled exception class, allowlist + `other`) | ≤ 30 | OB-03 |
| `coresync_rate_limit_hits_total` | counter | `limiter` (**67** named limiters found in the code, not ≈ 15; a test keeps the list complete) | ≤ 67 | OB-03 ✅ |
| `coresync_auth_attempts_total` | counter | `method` (password, google, facebook, passkey, mfa_totp, mfa_recovery, magic_link), `outcome` (success, failure, throttled) | ≤ 21 | OB-03 |
| `coresync_sessions_active` | gauge (from exporter) | — | 1 | OB-12 |
| `coresync_rate_limiter_fail_open_total` | counter | `op` (check, reset) | 2 | OB-03 |
| `coresync_gunicorn_workers` / `coresync_gunicorn_worker_aborts_total` | gauge (max) / counter | `service` | 4 | OB-03 |
| `coresync_security_events_total` (new value) | counter | `event` += `refresh_token_reused` | +1 | OB-03 |
| `coresync_scheduler_enqueue_failures_total` | counter | — | 1 | OB-04 |
| `coresync_jobs_queue_depth` | gauge | `queue` (default, ai, email, …≈ 4), `state` (ready, delayed, dead) | ≤ 12 | OB-04 |
| `coresync_job_last_success_timestamp_seconds` | gauge (max) | `job` (periodic jobs only, 25 today) | ≤ 30 | OB-04 |
| `coresync_job_last_duration_seconds` | gauge | `job` | ≤ 30 | OB-04 |
| `coresync_scheduler_last_tick_timestamp_seconds`, `coresync_worker_heartbeat_timestamp_seconds` | gauge | — / — (replicas are told apart by `instance`; hostnames aren't a closed list) | 2 per process | OB-04 ✅ |
| `coresync_mongo_command_duration_seconds` | histogram | `command` (find, aggregate, insert, update, delete, findAndModify, count, other); buckets 0.001…2.5 | ≤ 8 × 12 | OB-05 |
| `coresync_mongo_slow_commands_total` (> 100 ms) | counter | `collection` (≈ 45 known names, else `other`) | ≤ 46 | OB-05 |
| `coresync_mongo_command_errors_total` | counter | `command`, `code_class` (timeout, duplicate_key, not_primary, other) | ≤ 32 | OB-05 |
| `coresync_mongo_pool_checkout_wait_seconds` / `_pool_checkout_failures_total` / `_pool_checked_out` | histogram / counter / gauge (livesum) | — / `reason` (timeout, connection_error) / — | ≤ 16 | OB-05 |
| `coresync_redis_errors_total` | counter | `component` (rate_limit, pubsub, broker, lock, cache, other) | 6 | OB-05 |
| `mongodb_*` (mongodb_exporter, Percona): connections, opcounters, WiredTiger cache, replication lag, db size | various | `instance`, few op labels | ~ 400 | OB-05 |
| `redis_*` (redis_exporter): memory, evictions, clients, keyspace, command stats off | various | `instance` | ~ 150 | OB-05 |
| `coresync_email_total` | counter | `category` (≈ 10 template categories), `outcome` (sent, suppressed_undeliverable, suppressed_preference, failed) | ≤ 40 | OB-06 |
| `coresync_email_bounces_total` | counter | `kind` (hard, soft, complaint) | 3 | OB-06 |
| `coresync_email_send_duration_seconds` | histogram | — | 12 | OB-06 |
| `coresync_inbound_mail_last_poll_timestamp_seconds`, `coresync_inbound_mail_poll_failures_total` | gauge / counter | `mailbox` (bounce, support) | 4 | OB-06 ✅ |
| `coresync_push_total` | counter | `outcome` (sent, invalid_token_removed, failed, rate_limited). **Declared, not incremented: no push sender exists yet** (OI-009) | 4 | OB-06 |
| `coresync_webhook_deliveries_total` | counter | `outcome` (ok, http_4xx, http_5xx, timeout, blocked_ssrf, disabled) | 6 | OB-06 |
| `coresync_storage_operations_total` / `coresync_storage_operation_duration_seconds` | counter / histogram | `op` (put, get, delete, sign), `outcome` (ok, error), `backend` (s3, gridfs) / `backend` | ≤ 16 + 28 | OB-06 ✅ |
| `coresync_notifications_created_total` | counter | `kind` (≈ 15 notification kinds) | ≤ 15 | OB-06 |
| `coresync_ai_requests_total` | counter | `use_case` (≈ 5), `provider` (rules, anthropic, …≤ 3), `outcome` (ok, cache_hit, fallback, invalid_output, timeout, moderated, quota) | ≤ 105 | OB-07 |
| `coresync_ai_provider_duration_seconds` | histogram | `provider` | ≤ 36 | OB-07 |
| `coresync_ai_tokens_total` / `coresync_ai_cost_usd_total` | counter | `provider`, `direction` (input, output) / `provider` | ≤ 9 | OB-07 |
| `coresync_frontend_errors_total` | counter | `source` (fe, be, worker) — not message or URL | 3 | OB-08 |
| `coresync_frontend_errors_dropped_total` | counter | `reason` (rate_limited, oversize, invalid) | 3 | OB-08 |
| `coresync_csp_reports_total` | counter | `directive` (≈ 20 CSP directives) | ≤ 20 | OB-08 |
| `coresync_web_vitals_seconds` / `coresync_web_vitals_cls` | histogram | `metric` (LCP, INP, TTFB) + `route_group` (12 SPA sections: landing, today, values, goal, report, review, map, community, welcome, settings, info, admin) / `route_group`; buckets 8 (s: 0.1…8 incl. the good/poor thresholds) / 5 (CLS 0.05…0.5) | 3 × 12 × 11 + 12 × 8 = 492 | OB-22 ✅ |
| `coresync_web_vitals_rejected_total` | counter | `reason` (schema, size, rate_limited) | 3 | OB-22 ✅ |
| `probe_*` (blackbox_exporter) | gauge | `target` (≈ 6: proxy /health/ready, SPA, API ready, SMTP, IMAP, TLS cert) | ~ 120 | OB-08 |
| `node_*` (node_exporter), `container_*` (cAdvisor), textfile `coresync_backup_last_success_timestamp_seconds`, `coresync_backup_size_bytes`; keep-list includes `container_oom_events_total`, `node_timex_offset_seconds`/`_sync_status`, `node_filesystem_files_free`, `node_pressure_*` | various | `instance`, `name` (≈ 12 containers) | ~ 4 000 (filtered) | OB-09 |
| `alertmanager_*` (notifications sent/failed, alerts) | various | `integration` | ~ 100 | OB-20 |
| `prometheus_*` self-metrics + `coresync_metrics_scrape_series` guard | — | — | ~ 800 | OB-02 |

### 2.2 Business (OB-10…OB-13)

> **OB-10:** the binding definitions, sources, privacy basis, k-anonymity rule, exclusions and beta-exit mapping are in `docs/privacy/business-metrics.md` (approved by the owner). The tables below are the inventory. Where they differ, the note wins: `coresync_kpi` has 21 values, cohort rates are pooled over 7 cohort days, and stickiness is a helper in `analytics/metrics.py`.

Two sources, both **aggregate-only** (no user id, e-mail, IP, free text or per-user label ever leaves Mongo/the app):

**A. Live domain counters** (app, incremented at the domain choke point; names from a fixed allowlist, not free input) — OB-11:

| Metric | Labels → values | Series |
|--------|-----------------|-------:|
| `coresync_domain_events_total` | `event` (20, shipped OB-11: the `source: server` events of `analytics/events.json` — user_signed_up, user_logged_in, email_verified, value_created, goal_created, goal_achieved, action_created, check_in_recorded, report_generated, data_imported, invite_sent, invite_accepted, subscription_started/_canceled, survey_answered/_dismissed, experiment_exposed — plus account_deleted, data_exported, support_ticket_opened; client UI events are not counted; unknown → `other`) | ≤ 21 |
| `coresync_check_ins_total` | `status` (done, skipped) | 2 |
| `coresync_social_actions_total` | `action` (invite_sent, invite_accepted, invite_declined, match_computed, message_sent, report_filed, user_blocked, content_filtered) | 8 |
| `coresync_privacy_requests_total` | `kind` (export, erasure), `outcome` (completed, failed) | 4 |

> **OB-12 (implemented):** the generated, binding list is `docs/observability/metrics.md` (task OB-12; refresh cadence per family in its notes); privacy decisions in `docs/privacy/business-metrics.md` §11. Differences from the table below: `coresync_kpi` has 22 values; entities, users by state/language, social stock and all of B2 are **hourly** (job `aggregate_plan_stats` → `plan_stats` document), the rest is live with a 60 s cache; the exporter's Mongo user reads only `metrics_daily`, `plan_stats` and field-limited `metrics_view_*` views (no `users`, no plan collections); `users_by_state` has no `deletion_pending` and the two privacy-age gauges aren't built (export and erasure are synchronous, OI-011); the support backlog is split by `type` (feedback, bug, feature, support), tickets have no priority; `coresync_value_status` shares and goal-count breakdowns are suppressed by distinct users per bucket. Measured on the k6 data set: 86 samples from the `business` job (budget ≤ 500), one full collection 0.03 s, `plan_stats` job 0.02 s.

**B. Business exporter** (OB-12): a separate small process (backend image, `python -m metrics_exporter`, port 9192) with a **read-only Mongo user**, 60 s cache, scraped every 60 s. Keeps heavy queries out of the API workers and out of gunicorn multiprocess mode.

| Metric | Type | Labels → values | Series |
|--------|------|-----------------|-------:|
| `coresync_kpi` | gauge | `kpi` (≈ 30: dau, wau, mau, stickiness_ratio, north_star_users_7d, check_ins_per_wau, follow_through_rate_7d, activation_rate, retention_d1/d7/d30, funnel_* (6), nps_score, csat_mean, ai_acceptance_rate_7d, ai_helpful_rate_7d, goals_achieved, signups) — **last complete UTC day** from `metrics_daily` | 30 |
| `coresync_kpi_as_of_timestamp_seconds` | gauge | — (start of the day the KPIs describe) | 1 |
| `coresync_entities` | gauge | `kind` × `state`: values (active, archived) · goals (open, achieved, archived) · actions (active, archived) · check_ins (all) · users (total, verified) · reports (all) | 12 |
| `coresync_users_by_state` | gauge | `state` (active_30d, dormant, unverified, deletion_pending, email_undeliverable) | 5 |
| `coresync_users_by_language` | gauge | `language` (en, ru, es) — hidden when a bucket < 5, with complementary suppression (k-anonymity, note §5) | 3 |
| `coresync_social_stock` | gauge | `state` (invites_pending, connections, conversations_active) | 3 |
| `coresync_moderation_reports_open` / `coresync_moderation_oldest_open_age_seconds` | gauge | — | 2 |
| `coresync_support_tickets_open` / `_oldest_open_age_seconds` | gauge | `priority` (≤ 3) | 6 |
| `coresync_privacy_erasure_oldest_pending_age_seconds`, `coresync_privacy_export_oldest_pending_age_seconds` | gauge | — (GDPR 30-day SLA watch) | 2 |
| `coresync_email_outbox_pending`, `coresync_email_outbox_oldest_age_seconds` | gauge | — | 2 |
| `coresync_sessions_active` | gauge | — | 1 |
| `coresync_experiments_running`, `coresync_flags_enabled` | gauge | — | 2 |
| `coresync_exporter_scrape_duration_seconds`, `_last_success_timestamp_seconds`, `coresync_exporter_query_errors_total{query}` | gauge, counter | `query` (≈ 12) | ~ 14 |

**B2. Plan structure and quality** (OB-12; answers "how much do people actually fill in, and is the plan any good?"). Content-free: counts of *whether* a field is set, never the text, category or any value/goal/action content. Computed **once an hour** by a new `plan_stats` job (next to `jobs/analytics.py`, using `report.rules` thresholds and the report engine's own outputs so there is a single definition) into one small `plan_stats` document; the exporter only reads the latest document, so no collection scan runs at scrape time.

| Metric | Type | Labels → values | Series |
|--------|------|-----------------|-------:|
| `coresync_goal_target_fill_ratio` | gauge | `level` (min, mid, max): share of **open goals** that have that target set ("threshold fullness") | 3 |
| `coresync_goals_by_targets_filled` | gauge | `filled` (0, 1, 2, 3): open goals by how many of min/mid/max are set | 4 |
| `coresync_goal_issues` | gauge | `issue` (without_actions, without_targets, overdue, due_soon, stale, too_many_ongoing): open goals with the issue, same codes as `report/insights.py` | 6 |
| `coresync_users_with_insight` | gauge | `code` (`report.rules.SEVERITY`: VALUES_WITHOUT_GOALS, GOALS_WITHOUT_TARGETS, GOALS_OVERDUE, GOALS_NO_ACTIONS, GOALS_STALE, GOALS_DUE_SOON, FOCUS, WINS): users who currently have that report insight | 8 |
| `coresync_users_by_structure` | gauge | `stage` (no_values, values_only, goals_no_actions, active_plan): how far each user's plan got | 4 |
| `coresync_per_user_entities` | gauge | `kind` (values, goals, actions) × `stat` (avg, p50, p90) over users with ≥ 1 of that kind | 9 |
| `coresync_goals_by_weight` | gauge | `band` (low ≤ 2, neutral 3, high ≥ 4; bands from `report.rules`) | 3 |
| `coresync_actions_by_repeat` | gauge | `type` (none + `db.model.types.REPEAT_RULES`: daily, weekly, bi-weekly, monthly, yearly) | 6 |
| `coresync_alignment_score` | gauge | `stat` (avg, p10, p50, p90): report alignment score 0–100 across users with a report | 4 |
| `coresync_value_status` | gauge | `status` (none, aligned, needs_attention, over_invested): share of (user, value) pairs | 4 |
| `coresync_plan_follow_through_ratio` | gauge | `stat` (avg, p50): engine's 28-day done/expected per user | 2 |
| `coresync_plan_stats_as_of_timestamp_seconds` | gauge | — | 1 |

All of B2 is ≈ 67 series. Percentiles and shares are omitted when fewer than 5 users contribute (k-anonymity). Not exposed, ever: titles, descriptions, value/goal categories or any breakdown *by what* a value or goal is about (special-category risk); only *how complete* and *how consistent* the plan is.

**C. Revenue** (OB-13, **blocked on plan 10 billing**): `coresync_subscriptions` gauge `{plan (≤ 4), state (trialing, active, past_due, canceled)}` (16), `coresync_mrr` gauge `{currency (≤ 2)}` in minor units, `coresync_billing_events_total{event}` (≈ 8: trial_started, converted, renewed, canceled, payment_failed, refunded, dunning_recovered, plan_changed). Churn and conversion are queries, not metrics.

**Why not label business gauges by cohort date or acquisition channel:** an unbounded time label grows series forever. Trends come from the gauge's history in Prometheus (resolution: one value per day); exact per-cohort tables stay in `/admin/kpis`, CSV and Metabase.

## 3. Cardinality budget (hard limits)

Tier-1 target: one api (2 gunicorn workers), one events, one worker, one scheduler, one business exporter, 12 containers.

| Group | Budget (active series) | Guard |
|-------|-----------------------:|-------|
| API + events HTTP metrics (both services) | ≤ 8 000 | `sample_limit: 20000` per target; test `test_metric_cardinality` |
| SSE, security, auth, rate-limit, AI, email, push, webhook, storage, frontend counters | ≤ 1 500 | allowlist test |
| Jobs (dramatiq + new gauges) | ≤ 1 500 | — |
| Mongo (command histogram + exporter) | ≤ 700 | exporter collectors limited |
| Redis | ≤ 200 | — |
| Business (counters + exporter + plan quality) | ≤ 500 | exporter caps label values, `sample_limit: 1000` |
| Host + containers (node, cAdvisor, probes) | ≤ 5 000 | `metric_relabel_configs` keep-list, cAdvisor `--disable_metrics`, `--docker_only` |
| Prometheus self + Alertmanager | ≤ 1 600 (revised: measured 1 055 + 457; was ≤ 1 000 for Prometheus alone) | — |
| **Total head series** | **≤ 18 000 (alert at 25 000, scrape rejected at per-target limits)** | `prometheus_tsdb_head_series`, alert `SeriesGrowth` |

Storage at 15 s scrape (60 s for the business exporter): ≈ 18 000 series × 5 760 samples/day × ~1.5 B ≈ **155 MB/day → ≈ 4.7 GB for 30 days** (recorded in OB-20; re-measured in OB-21: ≈ 4 000 series, ≈ 30 MB/day locally, table in `docs/observability/prometheus-production.md`). Retention: 30 days and `--storage.tsdb.retention.size=8GB`, whichever comes first; scaling to T2 (2 api, 2 events, 2 worker) roughly doubles the HTTP and job groups only.

**Label rules (never break):**
- Never as a label: user id, e-mail, IP, token, session, request id, raw path or query string, free text, exception message, error `code` strings with ids, cohort date, goal/value titles, template or ticket id.
- A label may carry only a value from a closed list defined in code; unknown input maps to `other`. A new label value needs a Metrics-Catalog line.
- `url_rule` (Flask route template) is the only path-like label; `group_by="url_rule"` stays.
- Histograms: ≤ 12 buckets, chosen per metric; don't add `status` or `method` to a histogram unless the budget above allows it.
- Aggregate business gauges: smallest bucket shown is 5 users (k-anonymity), otherwise the series is dropped for that scrape.
- A new metric PR states: name, type, labels with value lists, expected series, source of truth, and a panel or alert that uses it. A metric nobody reads isn't added.

## 4. Metric → consumer map

Every metric above has at least one consumer, listed in [`Dashboards.md`](Dashboards.md) (panel) or the alert list in OB-14. `make metrics-check` (OB-02/OB-15) fails when a dashboard or alert references a metric that isn't in this catalog, and warns about catalog metrics nobody uses.
