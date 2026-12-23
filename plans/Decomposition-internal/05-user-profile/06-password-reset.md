# I-05.06 · Password reset

| Field | Value |
|-------|-------|
| **ID** | I-05.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-11.03, I-11.04 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /auth/forgot` (never reveals if the email exists) and `POST /auth/reset {token, password}`
- [x] 2. Reset bumps `token_version` (revokes sessions); FE pages
- [x] 3. Tests with Mailpit
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `backend/src/auth/password_reset.py`: `POST /auth/forgot {email}` (same answer for unknown emails, 5/10 min) and `POST /auth/reset {token, password}` (password policy checked before the 1-h token is consumed; bumps token_version, revokes all sessions and reset tokens, marks email verified, sends `password_changed`). `set_password()` is reusable for change-password. New `peek_token()` in email_tokens.
- FE: `components/PasswordReset.js` (ForgotPasswordForm inside the Login modal via 'Forgot your password?', PasswordResetLanding for /reset-password?token=… and /forgot-password, strength meter). Tests: `backend/test/test_password_reset.py`, FE PasswordReset.test.js.

## Value

Users who forget their password can get back in without contacting support.

## Acceptance criteria

- [x] Token single-use, 1 h TTL

