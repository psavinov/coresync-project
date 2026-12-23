# I-02.21 · Weekly automatic snapshot (Sunday 18:00 local)

| Field | Value |
|-------|-------|
| **ID** | I-02.21 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.17, I-12.09 |
| **Source** | [`02-report.md`](../../02-report.md) §2.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `report/weekly.py` job using the `next_run_at` per-user pattern
- [x] 2. Only active users; gated by `reports.auto_weekly`
- [x] 3. Emits `report.ready` notification once I-08 exists
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/weekly.py`: `ensure_schedules` (row per user in `schedules` kind `weekly_report`, removed on opt-out), `next_run(tz, after)` = Sunday 18:00 local (DST-safe), `create_weekly(db, user, run_at)` → snapshot (`trigger weekly`, `week` = local Sunday) or `opted_out` / `inactive` (no session used in 30 days) / `exists`. Unique partial index (user_id, week) — `REPORT_INDEXES` + migration `0022` (next **0023**).
- Gate: `users.reports.auto_weekly` (default on; no UI yet — Settings revamp / plan 7 can gate it per tier). `report.ready` comes from the snapshot producer (I-08.18).
- Jobs `jobs/weekly_reports.py`: `dispatch_weekly_reports` every 5 min (idempotency key per user + run time), `sync_weekly_report_schedules` daily 02:15, `create_weekly_report(user, run_at)`.
- Tests: `backend/test/test_weekly_reports.py`.

## Value

Active users get a fresh report every week without lifting a finger, building their history automatically.

## Acceptance criteria

- [x] Job is idempotent per user per week
- [x] DST-safe scheduling test

