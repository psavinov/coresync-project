# I-07.09 · Admin API: features and roles

| Field | Value |
|-------|-------|
| **ID** | I-07.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-07.05, I-07.08 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /admin/features`, `GET/POST/PUT/PATCH/DELETE /admin/roles…` validated against the registry
- [x] 2. Bump version, write audit log; delete only non-built-in roles with no assignments
- [x] 3. Stricter rate limit + optional `ADMIN_IP_ALLOWLIST`
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** gate `rbac/admin.py` `@admin_required(feature='admin.access')`: IP allow-list (`ADMIN_IP_ALLOWLIST`, IPs/CIDRs) → token → feature (403 + `admin_denied` event) → recent login (REAUTH_REQUIRED) → 60/min per admin (`util/rate_limit.hit`) → `admin.call` audit entry for every call. Endpoints `rbac/admin_controller.py` under `/api/v1/admin` (kept the existing prefix instead of bare `/admin`): features, roles list/get/POST/PUT, `PATCH roles/<id>/features` (null removes a key), DELETE (409 ROLE_BUILT_IN / ROLE_IS_DEFAULT / ROLE_IN_USE). Changes bump role `version` + global version and write role.create/update/delete with before/after. `/api/v1/admin/errors` and `/csp-reports` switched to the same gate; `decorator/staff_required.py` and `ADMIN_EMAILS` removed (compose, .env.example, e2e.env, docs, ASVS row, threat model). Tests: `backend/test/test_rbac_admin_api.py`; conftest got `make_admin(db)` and clears the entitlement cache per test DB. Docs: `docs/security/rbac.md` "Admin API". User grants/audit search/settings endpoints are I-07.10.

## Value

Staff can change what each tier includes without a deploy.

## Acceptance criteria

- [x] Every call (including reads) audited

