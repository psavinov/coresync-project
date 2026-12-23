# I-07.12 · `GET /me/entitlements` and `useEntitlement()` hook

| Field | Value |
|-------|-------|
| **ID** | I-07.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-07.05 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.5 Frontend |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Endpoint returning features, roles, plan name
- [x] 2. Load after login/refresh into AuthContext; `useEntitlement(key)` hook
- [x] 3. Vitest
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** backend `rbac/me_controller.py` (`GET /me/entitlements` + `/api/v1/…`, no-store; plan = latest billing-assignable assigned role else default; staff never a plan), registered in `app_factory.py`; tests `backend/test/test_me_entitlements.py`. Frontend: `getEntitlementsAPICall` (user.api), `AuthContext` holds `entitlements` + `refreshEntitlements` (loaded on every access-token change, cleared on logout, a failed load keeps the last copy), `client.js` `setEntitlementDeniedHandler` reloads on any 403 FEATURE_NOT_AVAILABLE/LIMIT_REACHED. Hooks in `src/context/useEntitlement.js` (`useEntitlement(key)` → value or `undefined` while unknown; `usePlan()`); a separate module so the many `vi.mock(AuthContext, {useAuth})` tests keep working. First consumer: ActionEditor hides the Google Calendar switch for new actions when `actions.google_calendar === false`. Vitest: `__tests__/context/entitlements.test.js` (incl. re-render after refresh), `actions.test.js`. Docs: `docs/security/rbac.md` "Frontend mirror".

## Value

The UI knows what the user can do and can hide or explain unavailable features.

## Acceptance criteria

- [x] Hook re-renders after entitlement refresh

