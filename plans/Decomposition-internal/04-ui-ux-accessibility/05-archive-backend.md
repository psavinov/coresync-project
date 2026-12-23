# I-04.05 · Backend: archive values and goals (`archived_at`)

| Field | Value |
|-------|-------|
| **ID** | I-04.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.06 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4, 00 §3 gap 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `archived_at` to values and goals; list endpoints exclude archived by default (`?archived=true` to include)
- [x] 2. `POST …/archive` and `POST …/restore`; hard delete purges after 30 days (job)
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/archive.py`: `archived_at` + `archive_group` (id of the item the user archived) on values, goals and actions. Archiving a value takes its active goals and actions; archiving a goal takes its descendant goals and their actions. Restore clears exactly that group, so separately archived items stay archived.
- Endpoints: `POST /users/<u>/values/<id>/archive|restore`, `POST /users/<u>/goals/<id>/archive|restore` (idempotent; return the item with `archived_at`). Goal restore → 409 if it was archived with its value/parent, or its value/parent is archived. Value restore → 409 if an active value now has the same title (archived titles don't block new values).
- GET values/goals/actions exclude archived unless `?archived=true`; report and `/notifications` ignore archived; new goals/actions can't be created under archived items (404). `DELETE` endpoints still hard-delete — I-04.06 switches the UI to archive + Undo.
- Purge: `jobs/archive.py` `purge_archived` (daily 03:30 UTC in `PERIODIC_JOBS`) deletes items archived > 30 days and their notifications. Migration `0010_archive_indexes` (sparse `user_id+archive_group` and `archived_at` on the three collections). Models expose `archived_at`.
- Tests: `backend/test/test_archive.py`, job test in `test_jobs.py`. Account deletion (I-05.09) must also remove archived items (it deletes by `user_id`, so it already does if it uses plain queries).

## Value

Deleting becomes reversible, and values/goals can be archived instead of lost.

## Acceptance criteria

- [x] Archived items disappear from lists and report inputs (and notifications; tested)

