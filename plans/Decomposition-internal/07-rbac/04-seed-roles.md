# I-07.04 · Seed default roles (idempotent, never overwrite)

| Field | Value |
|-------|-------|
| **ID** | I-07.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.03 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `scripts/seed_roles.py` from the §7.8 matrix
- [x] 2. Skip values changed by an admin (`updated_by`)
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `rbac/seed.py`: `ROLE_MATRIX` (§7.8; validated through `Role` models) and `seed(db)`. Missing role → created (`updated_by: "seed"`, `built_in`); seed-owned role → follows the matrix; admin-edited role (other `updated_by`) → keeps name/values, only gains features it lacks. Creates `rbac_settings {default_role: "free", version: 1}`; bumps its `version` when any role changed. Second run writes nothing.
- Runs as migration `0031_seed_roles` (so every DB, including the test `db` fixture, has the roles) and as `python -m scripts.seed_roles` (new package `backend/src/scripts/`, `_db.connect()` for operator CLIs).
- Gotcha: feature keys contain dots, so `features` is always written whole (Mongo 7 stores dotted keys fine, checked; `$set: {"features.values.max": …}` would nest).
- `reports.enabled` is set on tiers explicitly; `goals.max_per_value` is left to the registry default (unlimited). Free's "5 shown" goals suggestion cap is not a registry feature.
- Docs: `docs/security/rbac.md` (collections + seeding). Tests: `test/test_rbac_seed.py`. Next migration: **0032**.

## Value

Free, Advanced, Premium, Moderator and Admin roles exist with the agreed matrix, and admin edits survive re-seeding.

## Acceptance criteria

- [x] Running twice is a no-op

