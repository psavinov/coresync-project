# I-07.10 · Admin API: user roles, entitlements, audit, settings

| Field | Value |
|-------|-------|
| **ID** | I-07.10 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-07.09 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /admin/users/{id}/roles|entitlements`, `POST/DELETE …/roles`
- [x] 2. `GET /admin/audit`, `PUT /admin/settings`
- [x] 3. Safety: can't revoke last admin (409), can't remove own admin, billing-only roles
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** added to `backend/src/rbac/admin_controller.py` (same `@admin_required` gate): `GET/POST /api/v1/admin/users/<id>/roles`, `DELETE …/roles/<role>`, `GET …/users/<id>/entitlements` (uncached `compute`), `GET /api/v1/admin/audit` (filters + `before` paging), `GET/PUT /api/v1/admin/settings`. Safety: note required, source always manual (billing rule stays in `assignments.grant`), staff roles need a verified email, own-admin removal 409 `OWN_ADMIN_ROLE`, last admin 409 `LAST_ADMIN`, default role can't be staff or carry admin/moderation access. `test_rbac_grant_revoke` now allows `rbac/admin_controller.py` as a `grant` caller (gated, so no first-admin path). Tests: `backend/test/test_rbac_admin_users.py` (authorisation matrix anonymous/user/moderator/admin over every admin route, plus a route-coverage check). Docs: `docs/security/rbac.md`.

## Value

Staff can grant or revoke roles and inspect a user's effective entitlements safely.

## Acceptance criteria

- [x] Authorisation matrix test (anonymous/user/moderator/admin)

