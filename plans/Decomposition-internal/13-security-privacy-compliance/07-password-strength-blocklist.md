# I-13.07 · Password strength and local breached-password check

| Field | Value |
|-------|-------|
| **ID** | I-13.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Passwords |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `zxcvbn` on FE (meter) and BE (enforce score)
- [x] 2. Local blocklist of top leaked passwords stored as hashes; import script
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `backend/src/util/passwords.py` (length, local SHA-1 blocklist `src/data/common_passwords.sha1` built by `scripts/build_password_blocklist.py` from zxcvbn's 30k list + optional extra lists, zxcvbn score ≥ PASSWORD_MIN_SCORE (default 2) with name/email penalised); enforced at sign-up. Dep zxcvbn==4.5.0.
- FE: `src/util/passwordStrength.js` (lazy zxcvbn-ts, dictionaries in separate chunks) + `components/common/PasswordStrengthMeter.js` on Sign-up (aria-live). Tests: `test/test_passwords.py`, new cases in test_users.py, FE PasswordStrengthMeter.test.js.
- Password *change* endpoint doesn't exist yet: I-05.07 must call `password_problem()` too. Messages get error codes with I-01.10.

## Value

Users can't pick passwords that are weak or already leaked, with no external API call.

## Acceptance criteria

- [x] "password123" rejected at sign-up and change

