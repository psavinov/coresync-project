# I-08.01 · Rename `notifications` → `reminder_skips`

| Field | Value |
|-------|-------|
| **ID** | I-08.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.06 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Migration renaming the collection (same fields + TTL)
- [x] 2. Code change in the same release; 1-day compatibility read from the old name
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Migration `0015_rename_reminder_skips` renames `notifications` → `reminder_skips` (indexes travel; merges + drops the old one if both exist; down renames back). `util/reminder_skips.py` owns the name: writes go to `reminder_skips`; `skipped_action_ids` and `delete_many` also read/delete the old name while `READ_LEGACY = True`.
- **Follow-up (one day after deploy):** set `READ_LEGACY = False`, drop `"notifications"` from `OWNED_COLLECTIONS` in user_controller. `INITIAL_INDEXES` keeps the old name (0001 history); `EXPECTED_INDEXES` uses `REMINDER_SKIP_INDEXES`.
- The HTTP routes (`/notifications`, `/actions/<id>/notifications`) are unchanged — I-08.06 renames the due-today API.
- Tests: `backend/test/test_reminder_skips_rename.py`.

## Value

Frees the name `notifications` for the real inbox and removes a misleading name.

## Acceptance criteria

- [x] Skips keep working across the deploy

