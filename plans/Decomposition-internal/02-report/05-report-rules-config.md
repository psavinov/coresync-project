# I-02.05 · Versioned report rules config

| Field | Value |
|-------|-------|
| **ID** | I-02.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Metrics |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `report/rules.py` with thresholds (aligned band 0.05, stale 30 d, due soon 14 d, focus extremes) and `ALGORITHM_VERSION='2.0'`
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/rules.py`: `ALGORITHM_VERSION = "2.0"`, alignment (band 0.05, 30-day planned/done windows, 0.5 blend, neutral goal weight 3, 28-day follow-through), goal health (stale 30 d, due soon 14 d, > 5 ongoing goals), importance extremes (≥ 4 high, ≤ 2 low, > 50 % / > 70 % shares), ranking (top 3) and snooze (30 d); `as_dict()` for snapshots and the "How is this calculated?" panel.
- The legacy report controller now reads its thresholds from `rules`. `backend/test/test_report_rules.py` fails on any numeric literal other than 0/1 in comparisons or arithmetic in the engine files (report controller + `report/*.py` except rules).

## Value

All thresholds live in one place with a version, so they can be tuned and explained without changing the API.

## Acceptance criteria

- [x] No magic numbers remain in the engine code

