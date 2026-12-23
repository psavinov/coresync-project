# I-13.06 · Re-authentication for sensitive actions

| Field | Value |
|-------|-------|
| **ID** | I-13.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.08 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Account security |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Apply `requires_recent_auth` to email change, password change, delete, MFA changes
- [x] 2. FE re-auth dialog
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `@requires_recent_auth` (15 min) now guards: email change (inline `recent_auth_error()` in `PATCH /users/{id}` only when the email changes), password change and account deletion (`password_field=`: typing the current password counts as re-authentication, so password users aren't asked twice; Google-only accounts must re-authenticate before deleting), and all MFA changes (I-13.04). Ownership (403) is checked before recency.
- `POST /auth/reauth` (`backend/src/auth/reauth.py`): password, or a fresh Google ID token for the same email for Google-only accounts, plus the TOTP / recovery code when MFA is on; throttled per account; sets the session's `reauth_at`, and `session_response` now uses `reauth_at or created_at` as `auth_time` (kept across refreshes). `token_required` stores `g.auth_claims`.
- Frontend: `components/reauth/useReauth.js` + `ReauthDialog.js` ("Confirm it's you": password or Google button, plus code field with a recovery-code toggle when MFA is on); retries the action with the fresh token; cancel is silent. Wired into Settings save (email change) and Delete account; MFA settings use it (I-13.04). The API client no longer logs out on 401 `REAUTH_REQUIRED` / `REAUTH_FAILED` / `MFA_REQUIRED` / `MFA_INVALID`.
- Test tokens (`conftest.make_token`) now carry `auth_time = now` like real ones; re-auth tests pass an old one.
- Tests: `backend/test/test_reauth.py`, `frontend/coresync/src/__tests__/components/reauth.test.js`. Error codes documented in `docs/api/error-codes.md`, messages EN/RU/ES.
- Facebook-only accounts (legacy, no password) can't re-authenticate in-app; they can set a password via "Forgot password".

## Value

Changing email or password or deleting the account requires confirming it's really you.

## Acceptance criteria

- [x] Stale session prompted to re-enter password

