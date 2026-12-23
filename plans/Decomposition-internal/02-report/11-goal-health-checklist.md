# I-02.11 · Goal health checklist with Fix buttons

| Field | Value |
|-------|-------|
| **ID** | I-02.11 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.09 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Goal health |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Checklist rows from insights; Fix deep-links to the prefilled editor (goal detail route)
- [x] 2. Overdue → Update deadline / Mark achieved actions
- [x] 3. Empty state when everything is healthy
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/report/HealthChecklist.js` (report left column, under next steps): one row per (insight, goal) for GOALS_OVERDUE · DUE_SOON · WITHOUT_TARGETS (names the missing levels) · NO_ACTIONS · STALE; goals not loaded are skipped; VALUES_WITHOUT_GOALS stays with the value cards. Each row links the goal and has a Fix link: `/app/goals/:id?edit=deadline|targets|action&level=min` — GoalDetail's `editorFromSearch` opens the goal editor on the right tab (new `GoalEditor` prop `initialSection`) or a new action, then drops the param. Overdue rows also have "Mark achieved" (`updateGoal` from MyCoreSync; the goal leaves every row). "Hide for 30 days" dismisses that goal from that insight (`dismissInsightAPICall(code, goalId)`, Undo restores). Empty state "All your goals look healthy."
- Tests: `__tests__/report/reportPage.test.js`, deep links in `__tests__/canvas/goalDetail.test.js`. CSS 33.2 / 35 KB.

## Value

Each plan problem (no targets, overdue, no actions, stale, due soon) can be fixed in one click from the report.

## Acceptance criteria

- [x] Every insight row has a working CTA

