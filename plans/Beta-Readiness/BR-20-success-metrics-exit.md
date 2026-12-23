# BR-20 · Success metrics and exit criteria

| Field | Value |
|-------|-------|
| **ID** | BR-20 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P4 · Beta programme & product |
| **Estimate** | 0.5 d |
| **Depends on** | BR-04 |
| **Related tasks** | plan 14, I-16.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Questions → events written down. Remaining: run the day-1 event check on the beta environment (needs BR-10).

## Objective

Know what the beta must prove and when it's done.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] 3–5 questions the beta answers (activation, week-1/week-4 retention, AI draft acceptance, feature usage, NPS/qualitative) — _`docs/privacy/business-metrics.md` §9 (approved)_
- [x] Each question → metric → event(s); verify every event fires with correct properties on the beta environment — _§9.1 metric → events table and the day-1 check (commit 52ae5d7); the check itself runs on the beta environment after the first deploy (BR-10)_
- [x] Dashboards ready before day 1 — _OB-18: seven product dashboards plus Beta exit criteria in Grafana (aggregates only); values to recheck against `/admin/kpis` with beta data_
- [ ] Exit criteria for moving to public launch (metrics thresholds, no open Blocker/Must items, SR Critical/High closed) — _metric thresholds approved (OB-10, `docs/privacy/business-metrics.md` §9): activation ≥ 0.40 (pooled 7-day cohorts, 4 weeks in a row); D7 retention ≥ 0.25; D30 ≥ 0.15; north star ≥ 50 % of WAU and follow-through ≥ 0.60; AI acceptance ≥ 0.30 and helpful ≥ 0.70; ≥ 50 % of active users at `active_plan`; NPS ≥ 30 with ≥ 20 answers and CSAT ≥ 4.0; availability ≥ 99.5 % over 28 days; privacy requests never older than 30 days. Still open: the questions → events table and the check on the beta environment_

## Outputs

- Beta questions → metrics → events table
- Exit criteria

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
