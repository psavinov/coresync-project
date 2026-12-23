# I-02.03 · Done ✓ / Skip buttons in the notifications bell

| Field | Value |
|-------|-------|
| **ID** | I-02.03 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.02 |
| **Source** | [`02-report.md`](../../02-report.md) §2.4 UX |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add Done/Skip buttons to each bell item; optimistic update with rollback
- [x] 2. Undo toast after a check-in
- [x] 3. Accessible labels; Vitest
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Bell items get "✓ Done" and "Skip" buttons (44 px, labels "Mark \"…\" as done" / "Skip \"…\" today"). Optimistic: the item leaves the list immediately; on failure it comes back and an error toast shows. Success toast has Undo (DELETE the log, reload the due list). API helpers: `util/api/actionLog.api.js`; date = browser's local day.
- Backend: `GET /notifications` now leaves out actions already checked in today, so the badge count drops.
- The old "pause" icon (hide the reminder today, notification mode 1) is now labelled "Hide for today" so it isn't confused with the Skip check-in.
- Tests: `layout.test.js` (Done + Undo, Skip + rollback), `backend/test/test_action_logs.py` (due list).

## Value

The most natural check-in moment (the reminder) lets users record progress in one tap.

## Acceptance criteria

- [x] Checked-in items show their state and disappear from "due" counts

