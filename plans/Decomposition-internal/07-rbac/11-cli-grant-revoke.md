# I-07.11 · CLI `grant_role` / `revoke_role` (first admin)

| Field | Value |
|-------|-------|
| **ID** | I-07.11 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.03 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `python -m scripts.grant_role --email … --role admin --note …` (verified users only, idempotent, audited)
- [x] 2. `revoke_role` with last-admin rule and audited `--force-break-glass`
- [x] 3. Documented `mongosh` emergency snippet
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `rbac/assignments.py` (only writer of `role_assignments`): `grant()` → created/updated/unchanged (idempotent; new expiry updates; lapses an expired live row with `revoked_by: "system:expired"`; DuplicateKeyError from a concurrent grant = unchanged), `revoke()` → revoked/not_assigned, `LastAdmin` unless `force` (audited `role.revoke.break_glass`), `active_admin_count()`, billing limited to `assignable_by_billing` non-staff roles. Every change bumps `users.rbac_version` and writes `rbac/audit.record()` (insert-only, IP as keyed hash).
- CLIs: `scripts/grant_role.py` (`--email --role --note [--expires]`, verified accounts only, `granted_by: cli:<os-user>@<host>`), `scripts/revoke_role.py` (`--force-break-glass` also logs security event `role_revoke_break_glass`); shared `scripts/_cli.py`.
- Acceptance: `test_only_the_assignments_module_writes_role_assignments` scans `src/` (only `rbac/assignments.py` writes; only `scripts/grant_role.py` imports `grant`) and `test_audit_log_is_never_updated_or_deleted`. **I-07.09 must add `rbac/admin_controller.py` to the allowed `grant` callers.** Interim `ADMIN_EMAILS` gate still exists for `/admin/*` until I-07.09.
- Docs: `docs/security/rbac.md` (CLI, compose `run --rm api`, mongosh emergency snippet), runbook index row. Tests: `test/test_rbac_grant_revoke.py`. Not run against the compose stack (CLI writes the dev DB; unit tests cover it).

## Value

The first admin can only be created by someone with direct database access, never through the API.

## Acceptance criteria

- [x] No API, env var or sign-up path creates an admin

