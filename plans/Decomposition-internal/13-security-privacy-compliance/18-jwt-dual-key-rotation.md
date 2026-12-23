# I-13.18 · JWT secret rotation with dual-key verification

| Field | Value |
|-------|-------|
| **ID** | I-13.18 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Secrets |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Support `SECRET_KEY` + `SECRET_KEY_PREVIOUS` with `kid` header
- [x] 2. Rotation procedure in runbooks
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `auth/tokens.py`: `key_id(secret)` (12-hex fingerprint), `signing_keys()` (current, then `SECRET_KEY_PREVIOUS`), tokens signed with the current key and a `kid` header; verification picks the key by `kid` (tokens without `kid`, issued before, try every key). Config `secret_key_previous` (env `SECRET_KEY_PREVIOUS`, validated like SECRET_KEY).
- Also rotation-safe: unsubscribe links (itsdangerous key list), VERP bounce signatures, account-deletion erasure of error-event user hashes (both keys).
- Runbook: `docs/runbooks/secret-rotation.md` (normal + emergency rotation, side effects). I-12.20 can link it.
- Tests: `backend/test/test_secret_rotation.py`.

## Value

The signing secret can be rotated without logging everyone out.

## Acceptance criteria

- [x] Tokens signed with the old key validate until expiry

