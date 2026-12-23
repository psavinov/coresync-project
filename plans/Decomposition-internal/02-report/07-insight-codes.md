# I-02.07 · Insight codes with severity, entities and ranking

| Field | Value |
|-------|-------|
| **ID** | I-02.07 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.06 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Actionability, §2.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Define codes: values without goals, goals without targets, overdue, no actions planned, stale goals, due soon, focus extremes, wins
- [x] 2. Each insight: `{code, severity 1–3, entity_ids, params}`; priority = severity × value importance
- [x] 3. Merge the three priority warnings into one Focus insight
- [x] 4. Tests per code
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/insights.py` `build(values, goals, actions, logs, today)` → `{problems (ranked), top (first TOP_INSIGHTS), wins}`. Codes: `VALUES_WITHOUT_GOALS`, `GOALS_WITHOUT_TARGETS` (`params.missing` per goal), `GOALS_OVERDUE`, `GOALS_DUE_SOON` (14 d), `GOALS_NO_ACTIONS`, `GOALS_STALE` (no check-in for 30 d; goals younger than that are exempt), `FOCUS` (one insight; `params.reasons` from many_high_priority_goals / many_low_priority_values / many_low_priority_goals / too_many_ongoing_goals, plus the goal-importance distribution), `WINS` (achieved within 30 d, separate list).
- Insight shape `{code, severity, entity_ids (sorted), params, priority}`; priority = severity × the highest importance among involved values; order (-priority, -severity, code, ids) — deterministic. Severities and windows in `rules.SEVERITY`, `WINS_WINDOW_DAYS`.
- Tests: `backend/test/test_report_insights.py` (100 % branch coverage of insights.py).

## Value

Every finding becomes a structured, translatable, linkable item (e.g. `GOAL_NO_TARGETS` for goals g1, g2) that the UI can rank and act on.

## Acceptance criteria

- [x] Top 3 insights are deterministic for a fixture user

