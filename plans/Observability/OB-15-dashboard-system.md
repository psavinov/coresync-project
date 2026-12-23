# OB-15 · Dashboard system: folders, generator, lint, home

| Field | Value |
|-------|-------|
| **ID** | OB-15 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 1 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-04, plan 12 §12.6 |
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

- Done. Note: the generator writes the app's `exported_job` label (Prometheus renames the clashing `job`).

## Objective

A repeatable way to build consistent, simple dashboards in folders, validated in CI.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Layout under the tracked `monitoring/grafana/` tree (`spec/`, `dashboards/<NN-folder>/*.json`, `provisioning/`), generated JSON committed beside its spec; verify with `git check-ignore` that none of it is ignored
- [x] Folder layout and rules exactly as in `Dashboards.md`; provisioning with `foldersFromFilesStructure: true`, `allowUiUpdates: false`, `disableDeletion: true`
- [x] `monitoring/grafana/build_dashboards.py`: spec → JSON for stat, timeseries, table, text panels with shared defaults (units, thresholds, legend, tooltip, colours from the validated palette, `$__rate_interval`, datasource uid `prometheus`)
- [x] Move the existing `coresync-overview.json` panels into the new Platform dashboards (keep its uid as a redirect link until OB-16 finishes; then remove)
- [x] `make dashboards-check`: JSON valid, uid unique, panel count ≤ 12, folder known, queries parse (wrap each `expr` into a temporary rule file and run `promtool check rules`), metric names exist in the Catalog, no forbidden label in any query
- [x] Dashboard links: 'Admin home' with area tiles; per-dashboard links to runbook and sibling dashboards; annotations for releases and firing alerts
- [x] Datasources: Prometheus (existing) + Alertmanager (read-only) for the alert table; no other datasource
- [x] Grafana settings in provisioning: default home dashboard = Admin home; theme, timezone UTC, week start Monday, minimum refresh 30 s

## Outputs

- Generator + lint + Makefile target
- Provisioning files; Admin home dashboard skeleton

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

`monitoring/grafana/` now holds the generator (`build_dashboards.py`), the specs (`spec/*.py`), the generated JSON (`dashboards/<NN-folder>/`, `hidden/` for placeholders), read-only provisioning with `foldersFromFilesStructure`, an Alertmanager datasource, and `make dashboards` / `make dashboards-check` (stale JSON, uid/folder/panel limit, unit and description rules, every query parsed with promtool, metrics checked against `docs/observability/metrics.md`, forbidden labels, dangling links). Grafana settings (home dashboard, UTC, Monday, 30 s minimum refresh) are in the compose environment. Annotations for releases and firing alerts and sibling/Admin-home links are generated. The old overview was removed in OB-16's commit. Commit `[OB-15]`. `make dashboards-check` needs Docker (promtool) and is not part of `make check`.

## Acceptance criteria

- [x] Regenerating dashboards produces no diff (idempotent, committed); CI fails on an uncommitted regeneration
- [x] Lint fails on a panel referencing an unknown metric
- [x] Dashboards appear in the correct folders on a fresh Grafana
