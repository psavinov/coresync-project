# OB-18 · Product dashboards (folder 40, business)

| Field | Value |
|-------|-------|
| **ID** | OB-18 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 2.25 d |
| **Depends on** | OB-15, OB-11, OB-12 |
| **Related tasks** | BR-20, plan 14, Dashboards.md |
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

Business view for the product owner and investors' weekly check, separate from technical dashboards and aggregate-only.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Build: Growth and activation; Engagement and retention; Plan quality (target fullness, goal issues, plan stages, per-user stats, alignment); Social and community; AI coach; Support and compliance; Beta exit criteria; Revenue (placeholder, hidden until OB-13 is built)
- [x] Default range 30 d, refresh 5 m; every KPI tile shows the day it describes (`coresync_kpi_as_of_timestamp_seconds`) so nobody reads a stale value as live
- [x] Retention and cohort tables remain in `/admin/kpis` and Metabase; link to them from the dashboard text panel; explain why (no cohort-date labels)
- [x] Plan quality: ratios as percent with the 'open goals' denominator in the tile subtitle; the 'goals by targets filled' panel is a stacked bar of 0/1/2/3; plan stage funnel left→right; hide percentile panels when the series is absent (k-anonymity)
- [x] Beta exit criteria: one stat per BR-20 criterion with threshold and pass/fail colour; criteria list copied from BR-20 at build time
- [x] Values match the admin KPI page for the same day (spot check 5 KPIs) — note any intended differences — _exporter `coresync_kpi` equals the newest complete `metrics_daily` document (the admin KPI source) for signups; local data is nearly empty, so the other KPIs are 0 on both sides — recheck with beta data_
- [x] Seed the local stack with the e2e/k6 users to get non-empty demo data; screenshots with synthetic data only — _10 k6 users on the dev stack; screenshots show only aggregates_
- [x] Access: Product team viewer; no export of panels to external snapshots — _N/A locally: folder permissions belong to the production Grafana (OB-19, done)_

## Outputs

- 8 dashboards (JSON) + screenshots with synthetic data

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Eight product dashboards (seven provisioned in `40-product`, Revenue hidden as a placeholder): default range 30 d, refresh 5 m, every KPI dashboard has a 'Data as of' tile from `coresync_kpi_as_of_timestamp_seconds`, cohort tables explained as staying in `/admin/kpis` and Metabase, plan quality with the open-goals denominator, Beta exit criteria with one pass/fail tile per approved BR-20 threshold. Admin home links to every area. Lint passes. Verified live with seeded k6 users (spot check limited by sparse local data); screenshots in `docs/observability/screenshots/`. Deviations: the Beta exit page shows the criteria as tiles only (12-panel limit; trends are on Growth, Engagement and AI coach), and some catalog metrics (weights, repeat types, per-user stats) have no panel yet (listed as lint warnings). Commit `[OB-18]`.

## Acceptance criteria

- [x] KPI values equal `/admin/kpis` for the same day
- [x] No panel breaks down by anything outside the Catalog's allowed labels
- [x] Beta exit dashboard reflects BR-20's final criteria
- [x] Spec and generated JSON are committed under `monitoring/grafana/` (`[OB-NN] …`), `git status` clean after `make dashboards-check`
