# I-12.06 · Database migrations framework

| Field | Value |
|-------|-------|
| **ID** | I-12.06 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `backend/migrations/NNNN_*.py` with `up(db)` / optional `down`
- [x] 2. Runner `python -m migrations upgrade|status` recording `schema_migrations`
- [x] 3. Distributed lock document with TTL
- [x] 4. Expand → migrate → contract guide; fixture-DB test helper
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: package `backend/src/migrations/` (runner.py: discover, `schema_migrations`, lease lock in `migration_locks`, upgrade/--to/downgrade, `batched()` helper; CLI `python -m migrations status|upgrade|downgrade`; README with expand→migrate→contract rules). Migration files: `migrations/versions/NNNN_name.py`.
- Readiness check `migrations` (error while pending). Compose `migrate` one-off runs before `api`. Tests: `backend/test/test_migrations.py` (incl. second runner waiting on the lock). Test `db` fixture now applies migrations.

## Value

Data changes (renames, backfills, new fields) run once, in order, safely, on every environment.

## Acceptance criteria

- [x] Two concurrent runners → one migrates, one waits

