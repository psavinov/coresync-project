# I-05.07 · Change password

| Field | Value |
|-------|-------|
| **ID** | I-05.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /users/{id}/password {current, new}`; bumps `token_version`
- [x] 2. Settings › Account form
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `POST /users/<id>/password {current_password, new_password}` in `backend/src/auth/account.py` (checks current password + policy, Google-only accounts are pointed to 'Forgot your password?', bumps token_version, keeps only the current session and returns a fresh profile + token for it, sends password_changed). `set_password(..., keep_session_id)` in password_reset.py.
- FE: Settings › Security tab (`components/AccountSecurity.js` ChangePasswordForm with strength meter; tab uses mountOnEnter). Tests: `backend/test/test_account_security.py`, FE AccountSecurity.test.js.

## Value

Users can change their password; all other sessions are signed out for safety.

## Acceptance criteria

- [x] Other sessions are revoked; current one stays

