# B-023 · Passwords are limited to 72 bytes: only about 36 characters in Russian

| Field | Value |
|-------|-------|
| **ID** | B-023 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · passwords (`util/passwords.py`, bcrypt) |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15, I-13.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed. `util/passwords.hash_password` stores `sha256$` + bcrypt(base64(HMAC-SHA-256(key = bcrypt salt, password))): every character counts, any script; salt-keyed so a leaked plain SHA-256 can't be shucked. `verify_password` handles both formats and never raises; `needs_rehash` + `/auth/login` upgrade pre-B-023 hashes on the next successful login (conditional update on the old hash). Limit is now 256 characters (work bound), not 72 bytes. Also fixed: a > 72-byte login password reached bcrypt 5.0's `checkpw`, which raises (would have been a 500).
- All `bcrypt.*` calls moved into `util/passwords` (sign-up, login, change password, reset, delete account). Regression: `test/test_password_hashing.py` (64-char Russian passphrase sign-up + login, legacy upgrade, failed login keeps hash, bad input). ASVS V6.2.8/9, V11.2.2 → ✅ (✅ 128 · 🟨 51 · ❌ 2).

## Description

bcrypt takes 72 bytes; we reject longer passwords. Cyrillic letters are 2 bytes, so a Russian passphrase over ~36 characters is refused. ASVS requires ≥ 64 characters.

## Steps to reproduce

1. Sign up with a 40-character Cyrillic password → `PASSWORD_TOO_LONG`.

## Expected

Passwords of at least 64 characters in any script work.

## Actual

As described.

## Analysis

Pre-hash: bcrypt(base64(HMAC-SHA-256(pepper, password))) for new hashes with a version marker, verify old hashes as today and re-hash on login; or move to Argon2id with the same re-hash path. ASVS V6.2.8–9.
