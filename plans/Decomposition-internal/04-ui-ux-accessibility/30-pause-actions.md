# I-04.30 · Pause an action, or everything (vacation mode)

| Field | Value |
|-------|-------|
| **ID** | I-04.30 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-08.11, I-02.04 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Model: `actions.pauses [{from, until, source}]` (local days, `until` = first active day again, null = until resumed)
- [x] 2. Occurrences, due today, reminders, calendar feed and report leave paused days out
- [x] 3. Endpoints: pause / resume an action and the whole account
- [x] 4. SPA: pause menu on an action, "Pause everything" in Settings, banner on Today with Resume
- [x] 5. Old "stop reminding" becomes a pause (migration)
- [x] 6. Tests, test plans, docs
- [x] 7. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. util/pauses.py, endpoints …/pause and …/resume (action, account), users.paused. Pausing on a checked-in day starts tomorrow so that check-in keeps counting. SPA: PauseForm.js, PauseEverything.js (Settings › Notifications, banner on Today). Migration 0070 converts live mode-2 skips. The Today streak still needs a done check-in every day, paused or not.

## Value

"Stop reminding" hides an action from Today but still counts it as missed. A pause is one thing that Today, reminders, the calendar feed and the report all respect.

## Acceptance criteria

- [x] Paused days are never expected, before or after resuming
- [x] Resuming everything doesn't resume actions paused one by one
