# I-08.11 · `reminder_schedule` maintenance

| Field | Value |
|-------|-------|
| **ID** | I-08.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.06 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collection `{action_id, user_id, next_fire_at, local_time, tz}` indexed on `next_fire_at`
- [x] 2. Maintain on action create/update/delete and user timezone change
- [x] 3. DST tests via `zoneinfo`
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/reminder_schedule.py`: `next_fire_at(action, tz, now)` (next occurrence via `report.occurrences`, local `start_date` time → UTC with zoneinfo; gap times fire at the shifted instant, overlap uses fold=0), `sync_action`, `remove_actions`, `resync_user`, `user_timezone(user)` (stored profile tz → app default → UTC; never the request header). Rows `{_id = action_id, action_id, user_id, next_fire_at, local_time, tz}`.
- Maintained by action create/update/delete/archive/restore, goal + value archive/restore (resync user) and delete cascades, user timezone change (PATCH /users/<id>), account deletion (`OWNED_COLLECTIONS`), purge job. Migration `0016_reminder_schedule` (indexes + backfill of active notify actions; next number **0017**).
- Tests: `backend/test/test_reminder_schedule.py` (spring-forward, fall-back, gap/overlap, weekly/monthly/one-off, endpoints, backfill). The worker lease loop is I-08.12.

## Value

Each action with `notify` gets a correct next fire time, kept up to date on edits and timezone changes.

## Acceptance criteria

- [x] Next fire correct across DST transitions

