# I-04.32 · Actions directly under a value (goal optional)

| Field | Value |
|-------|-------|
| **ID** | I-04.32 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-04.08 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `goal_id` optional on actions and check-ins; then `value_id` is required
- [x] 2. Report, insights, what-if, archive/restore/delete, export and consistency check handle actions without a goal
- [x] 3. Value page: "Everyday actions" list with add, edit, pause, delete
- [x] 4. Quick add works with a value only
- [x] 5. Tests, test plans, docs
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. goal_id null = everyday action of the value (GoalTree › EverydayActions.js; ActionItem.js shares the menu with the goal page). Report: neutral goal factor 1. The CSV/JSON import still needs a goal per action.

## Value

Planning something small needs a goal first, and quick add is hidden without one.

## Acceptance criteria

- [x] A user with values and no goals can plan and check in an action
- [x] Deleting (and restoring) the value takes its direct actions along
