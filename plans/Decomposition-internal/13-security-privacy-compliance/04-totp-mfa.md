# I-13.04 · TOTP MFA with recovery codes

| Field | Value |
|-------|-------|
| **ID** | I-13.04 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-07.08 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 MFA |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Enrol (QR, verify code), recovery codes (hashed, one-time), disable with re-auth
- [x] 2. Login second step
- [x] 3. Tests (pyotp)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Backend (commit f7e1a6d): `auth/totp.py` (RFC 6238 in-house, tested against the RFC vectors — no pyotp dependency), `auth/mfa.py`: enrol `POST /users/{id}/mfa/setup` → `{secret, otpauth_uri}` (pending 15 min) → `POST …/enable {code}` → 10 recovery codes shown once; `POST …/recovery-codes`; `DELETE …/mfa`; all `@requires_recent_auth` (I-13.06 dialog). Login (password, Google, Facebook) answers `{mfa_required, mfa_token}` (5-min JWT, own audience, not usable as an access token) → `POST /auth/mfa {mfa_token, code | recovery_code}`. Wrong codes throttled per account (5 / 15 min); a TOTP step can't be replayed (`mfa.last_step`, atomic); a recovery code works once (atomic `$pull`).
- Storage: `users.mfa = {enabled, secret (Fernet), enrolled_at, last_step, recovery: [{salt, hash}]}`; key `MFA_ENCRYPTION_KEY` (falls back to SECRET_KEY; `*_PREVIOUS` decrypt and secrets are re-encrypted on use) — runbook `docs/runbooks/secret-rotation.md`, `.env.example`. `cryptography` (already locked via google-auth) declared in requirements.txt. Data export shows MFA status only. Profile JSON has `mfa_enabled`. Security notifications: MFA on/off, new recovery codes, recovery code used (EN/RU/ES).
- Frontend: Login dialog second step (code, or recovery code toggle; `MFA_EXPIRED` returns to the password step); `AuthContext.completeMfaLogin`; Settings › Security › Two-step verification (`components/TwoStepVerification.js`: QR via `qrcode-generator` loaded on demand + manual key, verify, recovery codes copy/download, new codes, turn off with confirm).
- Tests: `backend/test/test_totp.py`, `backend/test/test_mfa.py` (enrol, login step, replay, recovery once, expired/forged/revoked challenge, re-auth, key rotation, export, Google), `frontend/coresync/src/__tests__/components/mfa.test.js`.
- Not yet: MFA **required** for admin/moderator roles — needs RBAC roles (I-07.03+); add the check when staff roles exist. Passkeys later (plan 13).

## Value

Users can protect their account with an authenticator app.

## Acceptance criteria

- [x] Recovery code works once

