# OB-21 · Docs, runbooks, handover and acceptance

| Field | Value |
|-------|-------|
| **ID** | OB-21 |
| **Type** | Observability task |
| **Status** | 🟥 Blocked |
| **Phase** | P5 · Close |
| **Estimate** | 0.75 d |
| **Depends on** | OB-14, OB-16, OB-17, OB-18, OB-19, OB-20 |
| **Related tasks** | BR-04, BR-14, BR-20, docs/runbooks/README.md |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [ ] 5. Docs and Metrics-Catalog updated, task marked ✅ — _blocked on the owner: walk-through and sign-off, OI-010_

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Everything that doesn't need the owner is done and committed (`[OB-21]`). Left: (1) the owner's walk-through (SSO login, each folder, two drills, alert mail) and sign-off; (2) OI-010 Must: accept it or ship it with the next policy version; (3) cAdvisor series and the restart/OOM check on the first Linux host (OB-09 accepted gap); (4) first scrape of a production-mode API with the real token. Then tick the three open boxes, mark ✅ and sync.

## Objective

Anyone can operate, extend and trust the monitoring stack; the final numbers prove the budget held.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `docs/observability/`: README (what runs where, ports, access), `metrics.md` (living Catalog), `dashboards.md` (folders, how to add/change a dashboard), `adding-a-metric.md`, `alerts.md` (catalog + runbook map), `grafana-admin.md` (SSO, teams, break-glass) — _all exist; `grafana-admin.md` is `grafana.md` (written in OB-19), plus `prometheus-production.md` (OB-20) and `baseline.md`_
- [x] Runbooks index updated (`docs/runbooks/README.md`); every alert's runbook exists and says: what it means, first check, fix, who to call — _every alert now has an existing runbook file (6 alerts had none; added to api-health, edge-host, security-incident and the new monitoring runbook); numbered-steps style kept_
- [x] Update `docs/deployment-options.md` C14 and `docs/local-development.md` (monitoring profile, URLs, credentials, Grafana access); security docs (`threat-model.md`: Grafana and exporters as assets; `asvs-l2.md` V16 evidence)
- [x] Final measurement on the prod-override stack under k6 load: total head series, per-group series vs budget, disk/day, Prometheus RAM, dashboard load times; fill the table in the Catalog — _measured on the local dev-mode stack (the prod override needs real secrets and a Linux host); ≈ 4 000 series; the Prometheus+Alertmanager group budget revised to ≤ 1 600; table in `docs/observability/prometheus-production.md`_
- [x] Close the matching Beta-Readiness lines (BR-04 metrics/dashboards/alerts, BR-12 backup freshness, BR-13 cost visibility, BR-20 dashboards ready) with links — _BR-04 (two lines) and BR-20 ticked; BR-12 and BR-13 got notes only, their lines (production backup schedule, real caps) are still open_
- [ ] Walk-through with the owner: log in via SSO, open each folder, trigger two drills (stop worker, bounce spike), see alert mail
- [ ] Review items: all OI Blocker/Must closed or accepted; backlog of Should/Could kept — _reviewed: OI-003, OI-006, OI-012 done; **OI-010 (Must) is open**: the privacy-notice sentence and RoPA entry ship with the next policy version (re-consent), the owner decides to accept or schedule; Should/Could kept_

## Outputs

- Docs + final measurement table + walk-through notes

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Docs: `docs/observability/` now has README (what runs where), dashboards.md (21 dashboards, how to change or add), prometheus-production.md (setup, capacity, checks, final measurement, monitoring runbook), alongside metrics, adding-a-metric, alerts, grafana and baseline; runbook index and security docs (threat model N19, ASVS V16, deployment C14, local development) updated; all 71 alerts point to an existing runbook. Final measurement ≈ 4 000 series (budget 18 000), 247 dashboard queries < 2 s. **Open:** owner walk-through and sign-off, OI-010. Commits `[OB-20]`, `[OB-21]`.

## Acceptance criteria

- [x] Series total ≤ 18 000 (or budget revised with reasons) — _≈ 4 000 (group budget for Prometheus + Alertmanager revised to ≤ 1 600)_
- [x] `make metrics-check alert-rules-test dashboards-check` green in CI — _green locally; the repo has no CI service_
- [ ] Owner sign-off on the walk-through
- [ ] No open Blocker/Must items
