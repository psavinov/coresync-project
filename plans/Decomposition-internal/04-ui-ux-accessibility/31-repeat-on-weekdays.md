# I-04.31 · Repeat on chosen weekdays, as one action

| Field | Value |
|-------|-------|
| **ID** | I-04.31 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.28, I-16.16 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `weekdays` (0 = Monday … 6) on weekly and bi-weekly actions, in recurrence, reminders, feed (BYDAY), KPI statistics
- [x] 2. Editor: weekday picker
- [x] 3. Quick add creates one action with weekdays ("3 times a week" = 3 suggested days)
- [x] 4. Tests, test plans, docs
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. `weekdays` (0 = Monday) on actions; null = the start date's weekday. Bi-weekly parity counts from the Monday of the start week. "3 times a week" is three suggested days, not a flexible quota. Existing sets of single-day actions are left as they are.

## Value

"Mon/Wed/Fri" makes three actions today, so edits and statistics split three ways.

## Acceptance criteria

- [x] "Run Mon, Wed, Fri" creates one action due on those days
