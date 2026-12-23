# I-07.02 · RBAC models validated against the registry

| Field | Value |
|-------|-------|
| **ID** | I-07.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.01 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.4, §7.9 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pydantic `Role`, `FeatureGrant`, `Assignment`
- [x] 2. Reject unknown keys / wrong types
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `backend/src/rbac/models.py`: `FeatureGrant`, `Role` (`features` checked against the registry via `rbac.features.validate_value`; all errors reported at once; extra fields forbidden; `moderator`/`admin` can't be `assignable_by_billing`), `Assignment` (source manual/billing/system, billing can't grant staff roles, `expires_at` after `granted_at`, `is_active(now)`), `RbacSettings` (`_id: "global"`, `default_role`, `version`). Role ids: lowercase slug, 2–40 chars. No DB access; `to_bson()` round-trips.
- Tests: `backend/test/test_rbac_models.py`.

## Value

Roles and assignments can only contain known features with the right types.

## Acceptance criteria

- [x] Unknown feature → validation error

