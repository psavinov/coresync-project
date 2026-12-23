# I-04.08 · Value detail page with goal tree

| Field | Value |
|-------|-------|
| **ID** | I-04.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.07 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app/values/:valueId`: goal tree, sub-goals collapsible (accessible tree/disclosure)
- [x] 2. Status chips (On track / Overdue / Achieved), hide achieved filter
- [x] 3. "Add goal" (suggestions panel plugs in from I-03.13)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `canvas/GoalTree.js` + `GoalTree.module.css` on `/app/values/:valueId` (`tree` prop from CanvasRoute → MyCoreSync). Nested lists; sub-goals behind disclosure buttons (`aria-expanded`, `aria-controls`, "Show/Hide sub-goals of X"), Expand all / Collapse all; each row links to `/app/goals/:id`, shows its action count and a status chip with icon + text (`goalStatus`: achieved / overdue / on_track). "Hide achieved goals" filters the whole tree (orphans of hidden parents become roots). "Add a goal" opens the goal editor via `onAdd('goal')`; the suggestions panel plugs in with I-03.12/13.
- `/app/goals/:goalId` still renders the old GoalsDisplay (editing actions) until I-04.09. RU smoke and axe action-editor tests now start on `/app/goals/g1`.
- CSS budget 34.5 / 35 KB.
- Tests: `__tests__/canvas/goalTree.test.js`.

## Value

Users see all goals and sub-goals of a value in one indented, collapsible tree with clear status.

## Acceptance criteria

- [x] Keyboard can expand/collapse every node

