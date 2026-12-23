# I-02.23 · Change log of user edits (`entity_changes`)

| Field | Value |
|-------|-------|
| **ID** | I-02.23 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Traceability |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collection `{user_id, entity_type, entity_id, field, old, new, at}` with 1-year TTL
- [x] 2. Write from value/goal/action update and delete endpoints (helper, no PII beyond the user's own data)
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/change_log.py`: `record_changes(db, user, type, id, before, update)` (one entry per changed field, bookkeeping fields ignored), `record_lifecycle(… event)` for deleted / archived / restored, `history(db, user, type?, id?)`. Value / goal / action PATCH now read the document before the update (`ReturnDocument.BEFORE`) and log the diff; delete, archive and restore endpoints log lifecycle events. Goal cascades to sub-goals are not logged per child.
- Indexes `CHANGE_LOG_INDEXES` (per-entity history; TTL 365 d on `at`), migration `0014_entity_changes_indexes` (next: **0015**).
- Tests: `backend/test/test_change_log.py`. Account deletion (I-05.09) must also remove `entity_changes` and `action_logs`.

## Value

Records what the user changed, so the report can explain why a score moved.

## Acceptance criteria

- [x] Every update endpoint writes one entry per changed field

