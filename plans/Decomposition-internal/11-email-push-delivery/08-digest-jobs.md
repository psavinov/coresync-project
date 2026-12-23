# I-11.08 · Daily and weekly digest emails

| Field | Value |
|-------|-------|
| **ID** | I-11.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-11.07, I-12.09 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Per-user `next_run_at`; collect unread/undelivered items; render one email; mark delivered
- [x] 2. Skip empty digests; respect preferences and quiet hours
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/digests.py`: schedules `digest_daily` (08:00 local) / `digest_weekly` (Sunday 18:00 local) per user who uses that email mode (`ensure_schedules`); `send_digest(db, user, frequency, run_at)` → `sent` / `empty` (read items suppressed as `seen`) / `quiet` (items wait for the next one) / `opted_out` / `undeliverable` / `exists` (unique `digests` `_id` user:frequency:period). One email (template `digest` EN/RU/ES — native review needed; lines from `LINES` per code, max 20 + "…and N more") with unsubscribe headers and VERP; deliveries marked sent.
- Jobs `jobs/digests.py`: `dispatch_digests` every 5 min, `sync_digest_schedules` daily 02:30. `digests` in the deletion cascade.
- Tests: `backend/test/test_digests.py`.

## Value

Users who don't want instant emails get one tidy summary (08:00 daily, Sunday 18:00 weekly).

## Acceptance criteria

- [x] At most one digest per type per period

