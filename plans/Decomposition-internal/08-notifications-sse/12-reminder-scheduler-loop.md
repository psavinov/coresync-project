# I-08.12 · Reminder scheduler worker loop

| Field | Value |
|-------|-------|
| **ID** | I-08.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-08.11, I-08.03, I-12.08 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Every 30–60 s: lease due rows with `find_one_and_update`
- [x] 2. Skip if `reminder_skips` or `notify=false`; dedupe `reminder:<action>:<date>`
- [x] 3. Compute next occurrence
- [x] 4. Test with two concurrent workers
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/reminder_schedule.py`: `lease_due` (atomic, 2-min lease, oldest first), `fire` (removed if the action is gone / archived / notify off; `late` when > 6 h overdue; `skipped` for an active reminder skip or a check-in on that local day; else `notify(..., "reminder.due", "REMINDER_DUE", {summary}, data {action_id, goal_id, value_id, date}, priority high, dedupe "reminder:<action>:<local date>")`; then only the lease holder moves the row to the next fire or deletes it), `run_due(db, worker, now, limit)`.
- Job `jobs/reminders.send_due_reminders` every minute in the scheduler (registered in `jobs/registry.py`).
- Tests: `backend/test/test_reminder_worker.py` (two workers with an expired lease, interleaved batches, skips, late, one-offs). Email / push delivery of reminders is the router (I-11.07).

## Value

Reminders actually remind: a `reminder.due` notification is created at the right local time.

## Acceptance criteria

- [x] No duplicate reminders with two workers

