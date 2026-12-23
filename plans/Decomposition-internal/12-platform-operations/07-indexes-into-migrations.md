# I-12.07 · Move index creation into migrations

| Field | Value |
|-------|-------|
| **ID** | I-12.07 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.06 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Migration creating all current indexes
- [x] 2. `ensure_indexes()` becomes verify-only with a warning
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: index specs in `backend/src/db/indexes.py`; migration `0001_initial_indexes` creates them (same keys/options/names as before, so existing DBs are unaffected); runtime `prepare_database()` only verifies and logs missing indexes, except DEV_MODE which auto-applies pending migrations.
- New migrations that add indexes should append their specs to `EXPECTED_INDEXES`. Verified on real Mongo 7 in compose: upgrade, downgrade, re-upgrade.

## Value

Index changes become reviewed, versioned steps; runtime only verifies.

## Acceptance criteria

- [x] Fresh DB gets identical indexes

