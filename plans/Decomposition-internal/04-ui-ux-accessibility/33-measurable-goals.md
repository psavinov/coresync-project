# I-04.33 · Measurable goals: check-ins fill the ladder

| Field | Value |
|-------|-------|
| **ID** | I-04.33 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-04.09, I-02.02 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `goals.measure {unit, min, mid, max}` (optional, increasing numbers)
- [x] 2. `actions.progress_amount` (default 1), copied to the check-in
- [x] 3. `GET /users/<id>/goal-progress`
- [x] 4. Goal editor and goal page: number and unit, progress, level reached by itself
- [x] 5. Tests, test plans, docs
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. goals.measure, actions.progress_amount, action_logs.amount (missing = 1), GET …/goal-progress. Sub-goals don't roll up into their parent. An occurrence keeps the amount of its first check-in.

## Value

Minimum / Target / Stretch are free text ticked by hand; check-ins never move a goal.

## Acceptance criteria

- [x] 12 done check-ins of a "20 runs" goal show 12 of 20
- [x] Changing an action's amount doesn't rewrite past check-ins
