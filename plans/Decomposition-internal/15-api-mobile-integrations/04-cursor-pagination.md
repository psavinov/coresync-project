# I-15.04 · Cursor pagination on list endpoints

| Field | Value |
|-------|-------|
| **ID** | I-15.04 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.1 Pagination |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Helper `?limit=&cursor=` → `{items, next_cursor}`
- [x] 2. Apply to values, goals, actions, inbox, reports (social later); `all=true` for canvas
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/util/pagination.py` (keyset cursors over the sort fields + `_id`, nulls first, `limit` 50/200, 400 INVALID_CURSOR). Values (canvas order), goals and actions (create_date) answer `{items, next_cursor}` with `?all=true` for the canvas; reports (newest first) likewise; inbox gained `cursor`/`next_cursor` (old names kept). Old unversioned paths keep the bare arrays, so cached SPA builds work through the alias release. SPA: `listItems()`, canvas uses `?all=true`. Tests: test_pagination.py incl. stable ordering under concurrent inserts/deletes. Docs: docs/api/pagination.md. Social lists (contacts) not paginated yet ("social later").

## Value

List screens and mobile apps stay fast as users accumulate hundreds of items.

## Acceptance criteria

- [x] Stable ordering under concurrent inserts (test)

