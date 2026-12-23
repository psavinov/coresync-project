# I-12.09 · Per-user time-based scheduling helper (`next_run_at`)

| Field | Value |
|-------|-------|
| **ID** | I-12.09 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.08 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Generic `schedules {kind, user_id, next_run_at}` + lease loop + DST-safe next-run computation
- [x] 2. Tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/jobs/schedules.py` (DST-safe `next_daily_run` / `next_weekly_run`, `upsert_schedule`, leased `claim_due`, `complete`, `dispatch_due` enqueuing with per-user/run idempotency keys); migration `0002_schedules_indexes` (unique kind+user, kind+next_run_at).
- Tests: `backend/test/test_schedules.py` (winter/summer, spring gap, fall-back ambiguity, lease takeover, dispatch once). A consumer (e.g. weekly report I-02.21) registers a periodic job in `jobs/scheduler.py` that calls `dispatch_due`.

## Value

Per-user jobs ("Sunday 18:00 local") scale without one cron entry per user.

## Acceptance criteria

- [x] Correct firing across timezones and DST

