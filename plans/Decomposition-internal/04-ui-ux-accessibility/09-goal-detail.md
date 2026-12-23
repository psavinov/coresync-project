# I-04.09 · Goal detail page with targets ladder

| Field | Value |
|-------|-------|
| **ID** | I-04.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.08 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app/goals/:goalId`: 3-step targets ladder, tick "reached minimum" etc.
- [x] 2. Actions per level with schedule and last 4 weeks of check-ins
- [x] 3. Deadline countdown ("due in 12 days")
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. BE: goals have `reached` (`min` | `mid` | `max` | null; PATCH, null clears) and server-set `reached_at`; logged by the change log. FE `canvas/GoalDetail.js` at the top of `/app/goals/:goalId`: ladder (3 steps with the target text, `aria-pressed` toggle buttons; clicking the top reached step steps down one level), deadline countdown (Due in N days / Due today / Overdue by N days / No deadline), and each level's actions with schedule and 4 rolling weeks of done check-ins (`getActionLogsAPICall`).
- The old GoalsDisplay (action editing) still renders below it on the goal route; it goes with the legacy canvas removal (I-04.27). CSS 34.6 / 35 KB — next UI tasks must trim CSS (e.g. unused Bootstrap partials: accordion/breadcrumb/popover once the canvas goes).
- Tests: `__tests__/canvas/goalDetail.test.js`, BE `test_goal_ladder_level_persists_and_can_be_cleared`.

## Value

A goal's three levels (Minimum → Target → Stretch) become a visible ladder the user can climb, with actions and recent check-ins under each.

## Acceptance criteria

- [x] Ladder state persists via API

