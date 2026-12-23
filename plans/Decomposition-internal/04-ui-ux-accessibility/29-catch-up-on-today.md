# I-04.29 · Catch up on Today: yesterday's and overdue one-off actions

| Field | Value |
|-------|-------|
| **ID** | I-04.29 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.15, I-02.22 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `missed-occurrences` answers carry what the UI needs (repeat, version, dates)
- [x] 2. Today: "Catch up" with yesterday's repeats and one-offs of the last 7 days: Done / Skip
- [x] 3. One-offs: Move to today / Move to tomorrow
- [x] 4. Tests, test plans, docs
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. SPA: canvas/CatchUp.js; TodayView.checkIn takes a date. API: missed-occurrences items carry repeat, start_date, duration_minutes. Specs TOD-036/037 in 05-today-catch-up.spec.mjs.

## Value

An action missed yesterday can only be logged in the weekly review, and an undone one-off disappears.

## Acceptance criteria

- [x] Yesterday's action can be logged from Today, and the streak updates
- [x] A moved one-off is due on its new day and no longer missed
