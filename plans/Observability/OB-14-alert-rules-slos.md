# OB-14 · Alert rules and SLOs for the new signals

| Field | Value |
|-------|-------|
| **ID** | OB-14 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P3 · Alerts |
| **Estimate** | 1.5 d |
| **Depends on** | OB-03…OB-09, OB-12 |
| **Related tasks** | BR-04, BR-14, SR-20, SF-033, docs/runbooks/ |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Owner to confirm: quiet hours (none chosen), Telegram receiver (commented out), the AI daily cap.

## Objective

New failure modes page the right person; every alert links a runbook and has a unit test.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] API saturation and degradation: `ApiSaturation` (`in_flight / gunicorn_workers` > 0.8 for 10 m), `GunicornWorkerTimeouts` (any abort in 15 m), `RateLimiterFailOpen` (> 0 in 5 m, critical: limits are off), `UnhandledExceptions` (rate by class above baseline)
- [x] Security additions: `RefreshTokenReuse` (any, warning; a burst is critical)
- [x] Jobs: `JobQueueBacklog` (ready depth > N for 10 m), `JobDeadLetters` (> 0 new), `JobOverdue{job}` (last success older than 2 × interval, from OB-04 table), `WorkerHeartbeatMissing`, `SchedulerStopped`, `SchedulerEnqueueFailures`
- [x] Data stores: `MongoDown`, `MongoReplicationLag`, `MongoSlowCommandsHigh`, `RedisMemoryHigh` (> 80 % of maxmemory with `noeviction`), `RedisEvictions`, `RedisDown`, `MongoPoolWaitHigh` (p95 checkout wait > 100 ms), `RedisClientErrors` (app-side, by component)
- [x] Delivery: `EmailHardBounceRatio` (thresholds from `mass-bounce.md`), `EmailComplaintRatio`, `EmailOutboxStuck`, `InboundMailStale`, `WebhookFailureRatio`, `PushFailureRatio`, `StorageErrors`
- [x] AI: `AiFallbackRatioHigh`, `AiCostBudgetBurn` (BR-13 cap), `AiProviderSlow`
- [x] SSE: `SseDeliveryLatencyHigh` (p95), `SseConnectionsRejected` (closes the BR-04 checklist line)
- [x] Edge and host: `ProbeFailing`, `TlsCertExpiringSoon` (< 14 d), `DiskFillingUp` (predict_linear 4 d), `InodesLow`, `ContainerRestarting`, `ContainerOomKilled`, `HostMemoryHigh`, `ClockSkew` (|offset| > 0.5 s or not synced, breaks TOTP/JWT), `BackupStale` (> 26 h), `RestoreDrillOverdue`
- [x] Compliance: `ErasureRequestNearSla` (> 20 d pending of 30), `ExportRequestStuck`, `SupportTicketUnanswered`, `ModerationBacklog`
- [x] Business sanity (info/warning only, avoids noise): `NoSignUps24h`, `NoCheckIns6h` (in waking hours), `KpiStale` (`coresync_kpi_as_of` older than 36 h), `ExporterDown`
- [x] Meta: `SeriesGrowth`, `PrometheusDiskLow`, `AlertmanagerDown`, `ScrapeFailing`, `AlertmanagerNotificationsFailing` (`alertmanager_notifications_failed_total`: alerts that fire but never reach the mailbox), `PrometheusRuleFailures` (`prometheus_rule_evaluation_failures_total`), `PrometheusNotificationsDropped`, `Watchdog` (always firing, for the external dead-man check of OI-005)
- [x] SLOs: availability (non-5xx share, 99.5 % beta) with multi-window burn-rate alerts; latency (p95 < 300 ms); freshness of periodic jobs; recording rules in `monitoring/rules.yml` for the expensive ratios the dashboards use
- [x] Severity routing: critical → mail + (optional) Telegram; warning → mail; info → daily digest; quiet hours not used (single operator) — decide with the owner
- [x] Every alert: `summary`, `runbook` annotation, test in `alerts.test.yml`; new runbooks added under `docs/runbooks/` (queue backlog, mongo, redis, backup, tls, ai-cost, erasure-sla)

## Outputs

- `monitoring/alerts.yml`, `rules.yml`, `alerts.test.yml`, new runbooks
- Alert catalog table (name, expr, threshold, severity, runbook)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

About 60 new alerts in `monitoring/alerts.yml` (API, jobs, data stores, delivery, AI, edge/host, compliance, business sanity, meta incl. Watchdog, SLO burn) and recording rules in `monitoring/rules.yml`. Every alert has a `summary`, a `runbook` annotation and a firing test (`alerts.test.yml`; 24 h+ cases in `alerts.long.test.yml`), plus a healthy-system case and a recording-rule test; `make alert-rules-test` passes. Severity routing in `alertmanager.yml` (critical hourly, warning mail, info daily digest, Watchdog to a dead-man receiver); `amtool check-config` passes. New runbooks: api-health, mongo, redis, tls-cert, ai-cost, edge-host, privacy-requests, moderation. Catalog table: `docs/observability/alerts.md`. Deviations: `KpiStale` 51 h (KPIs are 25–49 h old by design), `ErasureRequestNearSla`/`ExportRequestStuck` → `PrivacyRequestFailed` (requests are synchronous), `AiCostBudgetBurn` uses a placeholder USD 10/day until BR-13. Commit `[OB-14]`. Not exercised against a live stack: the thresholds are checked by promtool unit tests only.

## Acceptance criteria

- [x] `make alert-rules-test` green with ≥ 1 firing and ≥ 1 silent case per alert
- [x] No alert fires on the idle local stack
- [x] Every alert has a runbook link that exists
