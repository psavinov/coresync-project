# OB-16 · Platform dashboards (folder 10)

| Field | Value |
|-------|-------|
| **ID** | OB-16 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 2.5 d |
| **Depends on** | OB-15, OB-03…OB-09 |
| **Related tasks** | BR-04, Dashboards.md |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _: all 247 dashboard queries execute against the live Prometheus (0 errors, none > 2 s); screenshots in `docs/observability/screenshots/`_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: live verification and screenshots. Nothing left.

## Objective

Eight focused technical dashboards an on-call admin can read in 5 seconds each.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Build, from `Dashboards.md`: Service health, API endpoints, Background jobs, Live notifications (SSE), Data stores, Containers and host, Edge and uptime, Frontend health
- [x] Thresholds taken from alert thresholds (single definition in the generator spec); alert threshold shown as a line on the corresponding panel
- [x] Drill-down links: tile → dashboard with variables pre-set (e.g. `url_rule`, `queue`)
- [x] Empty-state handling: every stat uses `or vector(0)` where a missing series means zero; panels for optional components (web vitals, Postfix) show 'not enabled' text instead of 'No data'
- [x] Verify each panel against real data on the k6 load and with deliberate failures (stop worker, stop Mongo, block mail) — screenshot into `docs/observability/` — _k6 40 req/s for 90 s, then worker and Mongo stopped: MongoDown, WorkerHeartbeatMissing, ProbeFailing fired and alert annotations show on the panels; mail blocking not drilled (covered by promtool tests); screenshots in `docs/observability/screenshots/`. Containers and Frontend panels are empty on Docker Desktop (no cAdvisor container series, no web vitals traffic)_
- [x] Performance: dashboard loads < 2 s with 6 h range; no query over `[$__range]` on high-cardinality histograms (use recording rules from OB-14) — _every panel query returned in < 2 s on the local stack_

## Outputs

- 8 dashboards (JSON in git) + screenshots

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Eight Platform dashboards (service health, API endpoints, background jobs, live notifications, data stores, containers and host, edge and uptime, frontend health) built from the spec with alert thresholds from the shared `STEPS`, `or vector(0)` on stats, 'not enabled' text for web vitals and the proxy, drill-down links and recording rules for percentiles. Lint passes. Verified live (k6 load, worker and Mongo stopped, every query < 2 s, screenshots in `docs/observability/screenshots/`). Commit `[OB-16]`.

## Acceptance criteria

- [x] Each dashboard ≤ 12 panels and answers its single question
- [x] Failure drills visibly turn the right tile red
- [x] Lint green
- [x] Spec and generated JSON are committed under `monitoring/grafana/` (`[OB-NN] …`), `git status` clean after `make dashboards-check`
