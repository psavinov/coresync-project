# I-07.03 · RBAC collections and indexes

| Field | Value |
|-------|-------|
| **ID** | I-07.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.02, I-12.06 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Migration for `roles`, `role_assignments` (unique active user+role), `rbac_settings`, `usage_counters` (TTL), `audit_log`
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `db/indexes.py` `RBAC_INDEXES` / `RBAC_COLLECTIONS` + migration `0030_rbac_collections.py` (creates the five collections, then indexes; `down` drops only the indexes).
- `role_assignments`: a live row carries `active: true`; `uniq_active_user_role` is unique on (user_id, role) with `partialFilterExpression {active: true}`. Revoking or lapsing must `$unset` `active` (and set `revoked_at`). Why not a filter on `revoked_at: null`: Mongo partial indexes can't express "missing/null" (`$exists: false`, `$type: null` unsupported or not in mongomock). Plus `user_revoked`, `role_active` (last-admin count).
- `usage_counters`: TTL on `expires_at` (writer sets period end + 7 d) + `user`. `audit_log`: `at`, `actor_at`, `target_at`; insert-only is enforced in code (I-07.11 adds `rbac/audit.py`).
- Erasure: `role_assignments`, `usage_counters` added to `OWNED_BY_USER_ID`; `roles`, `rbac_settings`, `audit_log` classified in `test_deletion_completeness.NOT_USER_DATA`.
- Tests: `test/test_rbac_collections.py` (mongomock). Not run against the compose Mongo (app user can't create a scratch DB); runs there with the next `python -m migrations upgrade`.
- Next migration number: **0031**.

## Value

Stores roles, assignments, global settings, usage counters and an insert-only audit log.

## Acceptance criteria

- [x] Indexes verified by a migration test

