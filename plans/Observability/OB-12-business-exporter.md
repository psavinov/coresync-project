# OB-12 · Business exporter (KPIs and stocks from Mongo)

| Field | Value |
|-------|-------|
| **ID** | OB-12 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P2 · Business metrics |
| **Estimate** | 2 d |
| **Depends on** | OB-10, OB-11 |
| **Related tasks** | SR-06, SR-17, SR-19, BR-20, plan 14 |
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

- Done in commit `[OB-12]` b6cc409. Step 4 verified on the isolated `coresync-e2e` stack (k6 data set, `--profile monitoring`): exporter scraped by Prometheus, counts equal direct Mongo counts, outage test passed. Dashboards come with OB-18, alerts with OB-14.

## Objective

Mirror `metrics_daily`, stock counts and plan-structure statistics (targets filled, goal issues, plan stages) into Prometheus without touching the API workers or exposing individuals.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] New process `python -m metrics_exporter` (backend image, own entrypoint; `prometheus_client` HTTP server on :9192, no Flask), compose service in `monitoring` profile, internal network only
- [x] Mongo user `coresync_metrics` (read-only on `metrics_daily`, `users`, `schedules`, `support_tickets`, `reports`, `deliveries`, `sessions`, `experiments`, `flags`, `invites`/social collections, `deletion_ledger`; no access to values/goals/actions content or `events`), created by `mongo/initdb/`, password from a secret file; add to the SF-029 prod override — _narrower than listed: `find` only on `metrics_daily`, `plan_stats` and six `metrics_view_*` views (status/type/channel/dates, no `_id`); no `users`, `schedules`, `deletion_ledger` or social collections, whose counts the hourly job computes instead. Created by `mongo/initdb/30-metrics-user.js` (fresh volume, `metrics-mongo-user` one-off on every `up`, `scripts/mongo_enable_auth.sh`); prod: secret file + `METRICS_TOKEN`_
- [x] Collector pattern: each query isolated, 5 s timeout, results cached 60 s, errors counted in `coresync_exporter_query_errors_total{query}` and the metric omitted (never a stale value without `…_as_of`); queries use counts and indexed fields only (no collection scans; verify with `explain`) — _explain shows IXSCAN for moderation, support, outbox, sessions and metrics_daily (integration test + live check)_
- [x] Gauges from the Catalog §2.2-B: `coresync_kpi{kpi}` (last complete day from `metrics_daily`) + `…_as_of_timestamp_seconds`, entities, users by state/language (k-anonymity cut), social stock, moderation backlog and oldest age, support backlog by priority, erasure/export oldest pending age, outbox pending and oldest age, sessions active, experiments/flags counts — _support split by `type` (no priority field); erasure/export ages and `deletion_pending` not built (synchronous flows, OI-011); entities, users by state/language and social stock are hourly from `plan_stats`_
- [x] Plan structure and quality (Catalog §2.2-B2): new hourly job `plan_stats` (in `jobs/`, beside analytics) runs aggregation pipelines over `values`/`goals`/`actions` (counts, `$bucket` for per-user stats; no content fields projected) and the latest `reports` (alignment score, value status, insight codes, 28-day follow-through), reusing `report.rules`/`report.insights` definitions, and upserts one `plan_stats` document; the exporter reads only that document. Check first that `reports` holds the needed outputs per user, else compute from the engine inputs — _`reports.metrics` holds alignment, follow-through and value status (latest per user, 35 days); insight codes and goal issues run `report.insights.build` live on the same inputs, so users without a recent report count too_
- [x] Entity gauges extended to `coresync_entities{kind,state}` (active/archived/achieved) from `estimatedDocumentCount`-style counts; test that archived and achieved are counted separately
- [x] Tests: target fill and goal-issue counts match a hand-built fixture (goals with 0/1/2/3 targets, overdue, stale, no actions); percentiles omitted below 5 users; the job never reads text fields (assert projection)
- [x] Scrape protection: not published to the host, scraped by Prometheus over the internal network; `METRICS_TOKEN` bearer required outside dev mode (same as the API) — _wsgiref server with bearer check; settings refuse a short token or the committed password outside dev mode_
- [x] Cost: run time of one full collection < 1 s on the k6 data set; documented; Mongo secondary read preference when a replica set exists — _k6 data set: collection 0.03 s, job 0.02 s; `secondaryPreferred` always set (ignored on a standalone)_
- [x] Tests: fake Mongo (mongomock or the test DB) for each collector; the k-anonymity cut; a test that the exporter's user cannot read `values`/`events` (integration, skipped without `MONGO_TEST_URI`) — _`test/test_business_exporter.py`; the integration test runs the real JS with mongosh_

## Outputs

- `backend/src/metrics_exporter/` + tests
- Compose + prod override service, Mongo init script, secret docs
- Catalog rows with refresh cadence

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-011 | Privacy-request age gauges have no source (export and erasure are synchronous) | Could | ⬜ Open |

## Summary

Commit b6cc409. `python -m metrics_exporter` (backend image, :9192, compose `metrics-exporter` in `monitoring`, scrape job `business` every 60 s, no published port) serves 30 metric families declared in `metrics/definitions.py` with scope `exporter` (worst case 192 series with `other`; 86 samples on the k6 data). Its own collector runs 8 isolated queries (5 s timeout, 60 s cache). A failed query is counted and its metrics are left out. Every value passes `metrics_exporter.privacy` (k ≥ 5, complementary suppression).

- **Trust boundary:** user `coresync_metrics` can `find` on aggregates and field-limited views only (integration test: `values`, `events`, `users`, `abuse_reports`, `reports`, `action_logs` all refused). Production reads the password from a secret file. The prod `mongo` service blanks the variable, so a fresh volume never creates the user with the local password.
- **Hourly job** `aggregate_plan_stats` (`analytics/plan_stats.py`) writes one `plan_stats` document: entities, user states and languages, social stock, and all of B2 from `report.insights.build` and the latest reports. Text fields are never projected; targets become booleans in Mongo.
- **KPIs:** helpers `stickiness`, `pooled_cohort` and `surveys_7d` added to `analytics/metrics.py` (pure functions). The existing behaviour is unchanged: the only effects outside observability are the new job's catalogue snapshot entry and the new `plan_stats` collection.
- **Verified** on `coresync-e2e` with the k6 data set: entity counts, target fill (170/172), plan stages and filled-target buckets equal direct Mongo counts. KPIs equal `metrics_daily` for, the row `/admin/kpis` shows. Stopping the exporter left the API at 200 while `up{job="business"}` went to 0.
- **Limits:** goal issues use the UTC date as "today", not each user's local date. The pooled KPIs differ from the per-day cohort rates in `/admin/kpis` by design (OB-10 §2). With no consenting users on the k6 data set, DAU/WAU/MAU are 0 and the floored KPIs are absent. `test_rbac_enforcement::test_counter_resets_with_the_period_and_expires` fails on HEAD as well (not related).

## Acceptance criteria

- [x] Target fill, goal issues, plan stages and entity counts equal a direct Mongo count on the k6 data set
- [x] All exporter gauges appear in Prometheus with values matching `/admin/kpis` for the same day — _apart from those with no data or under the floor on the k6 set (alignment needs reports)_
- [x] Exporter outage doesn't affect the API (verified by stopping it)
- [x] No label or value can identify a user; buckets < 5 are absent
