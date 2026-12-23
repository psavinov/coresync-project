# I-08.21 · Morning summary notification (later)

| Field | Value |
|-------|-------|
| **ID** | I-08.21 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-08.12, I-08.05 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Per-user `next_run_at` at the preferred hour
- [x] 2. Suppress per-action reminders when enabled
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `notifications/morning.py` on the per-user `schedules` pattern (kind `morning_summary`): `PATCH /notification-preferences` with `morning_summary: "HH:MM"` calls `sync_user` (adds/moves the row to that local time, DST-safe via `next_daily_run`; `null` removes it); `sync_morning_summary_schedules` (02:45) repairs drift; `dispatch_morning_summaries` (every minute) enqueues `send_morning_summary` (jobs/digests.py). `send` counts active actions due that local day without a check-in and sends one `reminder.due` notification, code `MORNING_SUMMARY` {count, summary} (summary text in the user's language for the reminder email), dedupe key `morning:<user>:<date>` → exactly one per day; skips when off, late (> 6 h) or nothing due.
- While the summary is on, `util/reminder_schedule.fire` returns `summarized` instead of sending per-action reminders (rows still move on). FE inbox text `inbox.codes.morning_summary_one/_other`; digest line added. Tests `backend/test/test_morning_summary.py`.
- **Left (other task):** no settings screen for notification preferences yet, so the time can only be set through the API; RU/ES inbox strings with I-01.15/16.

## Value

Users who prefer one daily nudge get "Today you have 4 actions" instead of one per action.

## Acceptance criteria

- [x] Exactly one summary per day

