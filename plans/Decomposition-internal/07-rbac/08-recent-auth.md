# I-07.08 · Recent-authentication requirement (`auth_time`)

| Field | Value |
|-------|-------|
| **ID** | I-07.08 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `auth_time` claim at login
- [x] 2. `requires_recent_auth(minutes=15)` → 401 `REAUTH_REQUIRED`
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Step 1 was already in place: `auth/tokens.issue_token` sets `auth_time`, and `session_response` passes the session's `created_at`, so a refresh keeps the original login time (`test_cookie_sessions::test_refresh_rotates_the_cookie_and_keeps_auth_time`).
- New: `backend/src/decorator/recent_auth.py` — `requires_recent_auth(minutes=15)` (sets `g.current_user` like `@token_required`; 401 `REAUTH_REQUIRED` + `max_age_minutes` when the login is older or the token has no `auth_time`; 30 s clock-skew slack; security event `reauth_required`). Code documented in `docs/api/error-codes.md`; EN/RU/ES messages in `errors.json`.
- Tests: `backend/test/test_recent_auth.py` (fresh/old/missing claim, bad token, refresh after 20 min still gets REAUTH_REQUIRED).
- Not used by any endpoint yet: the admin API (I-07.10) applies it. The web app has no admin UI, so no client handling was added; when one is, a REAUTH_REQUIRED 401 must send the user to log in, not retry a refresh.

## Value

Admin and sensitive actions need a fresh login, so a stolen long-lived session can't do damage.

## Acceptance criteria

- [x] Refreshing a token doesn't reset `auth_time`

