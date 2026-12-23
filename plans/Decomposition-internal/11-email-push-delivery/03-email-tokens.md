# I-11.03 · `email_tokens`: hashed, single-use tokens

| Field | Value |
|-------|-------|
| **ID** | I-11.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Security emails |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collection with token hash, purpose, user, TTL (24 h verify / 1 h reset)
- [x] 2. Create/consume helpers
- [x] 3. Tests: reuse, expiry, wrong purpose
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/auth/email_tokens.py` (`create_token` → raw token, only SHA-256 stored as _id; purposes verify_email 24 h, change_email 24 h, reset_password 1 h; `consume_token` atomic find_one_and_delete; new token invalidates older ones; `revoke_tokens`). Migration `0004_email_tokens_indexes` (user+purpose, TTL).
- Tests: `backend/test/test_email_tokens.py`.

## Value

Verification and reset links are safe: hashed at rest, single use, short-lived.

## Acceptance criteria

- [x] Raw tokens never stored

