# I-12.13 · Metrics: Prometheus exporter + local Grafana

| Field | Value |
|-------|-------|
| **ID** | I-12.13 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.03 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6 Metrics |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `prometheus-flask-exporter` RED metrics; job duration/failure metrics
- [x] 2. Compose `monitoring` profile: Prometheus + Grafana with a starter dashboard
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/metrics.py` (`init_metrics(app, service)` from `app_factory`): prometheus-flask-exporter, prefix `coresync`, `group_by="url_rule"`, label `service`; excludes `/metrics`, `/health*`, `/ping`, `/events/stream`; `coresync_app_info`; events service adds `coresync_sse_open_streams`. Multiprocess mode when `PROMETHEUS_MULTIPROC_DIR` is set (compose `api`: `/tmp/prometheus`), with `backend/src/gunicorn.conf.py` hooks (`on_starting` empties the dir, `child_exit` marks dead workers). Worker: dramatiq's `Prometheus` middleware in `jobs/runtime.build_broker(metrics=…)` → :9191 (internal only).
- Config: `METRICS_ENABLED` (default off; compose sets true), `METRICS_TOKEN` (bearer; required ≥ 16 chars outside dev mode, ConfigError otherwise); `.env.example` updated. Deps: `prometheus-client==0.26.0`, `prometheus-flask-exporter==0.23.2` (relocked).
- Compose `monitoring` profile: `prom/prometheus:v3.5.0` (:9090, 7-day retention, `monitoring/prometheus.yml` scrapes api/events/worker) and `grafana/grafana-oss:12.1.0` (:3001, anonymous Viewer, provisioned datasource + dashboard `monitoring/grafana/dashboards/coresync-overview.json`, 19 panels: overview stats, RED per endpoint, jobs, live notifications). Ports overridable (`PROMETHEUS_PORT`, `GRAFANA_PORT`).
- Tests: `test/test_metrics.py` (7): off by default, RED series per url_rule, token, events gauge, prod config guard, worker middleware toggle, gunicorn hooks. Backend 1004 passed, coverage 97 %. Verified live on the `coresync-e2e` project with ports 19090/13001 while the E2E suite ran.
- Not covered (later): scheduler process metrics, email delivery outcomes, Mongo slow queries, SSE delivery latency + load test (I-08.20, now unblocked), alert rules (with I-12.20 runbooks).

## Value

Request rates, errors, latency and job health become visible on a dashboard.

## Acceptance criteria

- [x] Dashboard shows live data locally (checked: 4/4 targets up, 22 API endpoints, 5 job actors, open SSE streams; screenshot without errors or empty panels)

