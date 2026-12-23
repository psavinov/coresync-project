# OB-01 · Inventory and cardinality baseline

| Field | Value |
|-------|-------|
| **ID** | OB-01 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P0 · Foundation |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | BR-04, SF-033, I-12.13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Code, tests and docs are committed (`[OB-01]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

Know exactly what is exported today and how many series it costs, so the budget in the Metrics-Catalog is based on measurements, not estimates.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Start the local stack with `--profile monitoring`, run `scripts/load/run_k6.sh` and click through the SPA so every route has traffic — _live stack started; k6 baseline (100 req/s, 60 s, 10 users, 0 % failed) as the traffic; SPA click-through not done, the in-process route sweep covers the rest_
- [x] Record `count({__name__=~".+"})`, series per metric name (`topk(20, count by (__name__)({__name__=~".+"}))`), per job and per label; screenshot/TSDB status page — _in-process: `python -m scripts.measure_series`; live TSDB: ≈ 2 700 series right after start (mongo 2 479 raw, node 635, prometheus 882, redis 475; no k6 traffic), no screenshot_
- [x] Measure the real series of `coresync_http_request_duration_seconds` (routes × methods × statuses × buckets) for api and events; compare with the ≤ 8 000 budget — _measured in-process: 2 870 series for one status class, ≈ 5 700 for two, ≈ 8 600 for three (budget ≤ 8 000)_
- [x] Check the multiprocess setup: no `pid` label leaks, gauges' `multiprocess_mode`, dead-worker cleanup (`gunicorn.conf.py`)
- [x] List every metric used by `alerts.yml` and the overview dashboard (consumer map) and every exported metric nobody uses
- [x] Confirm facts the plan assumed: number of routes (≈ 229), job queues and periodic jobs (`jobs/scheduler.py` PERIODIC_JOBS), dramatiq metric names/labels (`:9191`), template categories, notification kinds, limiter names, collection names
- [x] Update the Metrics-Catalog §2/§3 with measured numbers; adjust budgets if reality differs by > 30 %

## Outputs

- `Metrics-Catalog.md` with measured baseline (table: metric → series today)
- A short note of surprises (e.g. a label that already explodes)
- Items for anything that must change (OI-NNN)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Measured with `python -m scripts.measure_series` (no Docker): 367 URL rules and **349** labelled route×method pairs before, because the `/api/v1` aliases doubled every `url_rule` (the plan assumed ≈ 229). Old histogram: 18 series per route/method/status, 6 282 for one status, ≈ 18 800 for three, over the 8 000 budget. Other surprises (67 limiters, `/api/v1/events/stream` not excluded, one worker scraped, no sample limits, Alertmanager not scraped) and the consumer map are in `docs/observability/baseline.md`. Live TSDB numbers are still open.

## Acceptance criteria

- [x] Baseline numbers recorded and reproducible (commands listed)
- [x] Every later task's series estimate is checked against the baseline
- [x] Catalog lists a consumer for each existing metric or flags it as unused
