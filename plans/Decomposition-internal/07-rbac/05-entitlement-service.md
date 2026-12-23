# I-07.05 · Entitlement service with merge rules and cache

| Field | Value |
|-------|-------|
| **ID** | I-07.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-07.04 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `entitlements(user_id)`: active roles or default role; bool = OR, limit = max, None = unlimited
- [x] 2. Per-request (`flask.g`) + 60 s in-process cache keyed by versions
- [x] 3. Tests: merge semantics, expiry, revocation, fallback, cache invalidation
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `backend/src/rbac/service.py`: `entitlements(user_id, db=None)` → frozen `Entitlements` (`enabled()`, `limit()` raise TypeError on the wrong kind; `roles`, `assigned`, `features`, `as_dict()`); `compute()` (uncached), `merge()`, `active_assignments()`, `active_roles()`, `settings()`.
- **Decision:** the default role is *always* merged in, not only when there are no assignments (the plan's sketch said `active_roles or [default]`, but §7.4 says every user implicitly holds it and a staff-only user would otherwise lose the free tier's product limits). With OR/max this never lowers a paid tier.
- Cache: `flask.g` memo + process `_Cache` (60 s, thread-safe) keyed `(user_id, rbac_settings.version, users.rbac_version)`; TTL also capped at the earliest assignment expiry. Only the settings `_id` lookup happens per request; the user version comes from `g.current_user` (loaded by `token_required`). Invalidation API: `bump_global_version(db)`, `bump_user_version(db, user_id)` (`$inc users.rbac_version`), `forget()` for the same request.
- Docs: `docs/security/rbac.md` "Entitlements". Tests: `test/test_rbac_service.py` (merge, expiry, revocation, fallback, versions, TTL, memo).
- For I-07.06/I-07.11/I-07.09: every grant/revoke must `bump_user_version`; every role/settings edit `bump_global_version`.

## Value

Code can ask one question, "what may this user do?", and get a fast, correct answer that changes within 60 s of an admin edit.

## Acceptance criteria

- [x] Role change effective on next request after version bump

