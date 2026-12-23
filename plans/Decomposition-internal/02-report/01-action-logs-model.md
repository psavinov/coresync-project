# I-02.01 · `action_logs` collection for check-ins

| Field | Value |
|-------|-------|
| **ID** | I-02.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`02-report.md`](../../02-report.md) §2.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pydantic model `{user_id, action_id, goal_id, value_id, occurrence_date, status: done|skipped, note≤280, created_at}`
- [x] 2. Unique index `(action_id, occurrence_date)` and (non-unique) `(user_id, occurrence_date)`
- [x] 3. Repository functions + unit tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `db/model/action_log.py` `ActionLog` (`occurrence_date` = the user's local day as `YYYY-MM-DD`, `status` done|skipped, `note` ≤ 280). `util/action_logs.py`: `record_check_in` (upsert per occurrence, keeps `created_at`, returns `(log, created)`), `delete_check_in`, `list_logs(from, to, action_id)`. Indexes `ACTION_LOG_INDEXES`, migration `0013_action_logs_indexes` (next: **0014**). The user index is not unique (several actions per day).
- Tests: `backend/test/test_action_logs.py`.

## Value

Creates the data foundation that lets CoreSync measure follow-through, the product's core promise.

## Acceptance criteria

- [x] Duplicate check-in for the same occurrence is rejected/upserted, never duplicated

