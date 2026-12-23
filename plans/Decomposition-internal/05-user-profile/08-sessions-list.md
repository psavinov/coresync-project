# I-05.08 · Active sessions list with revoke

| Field | Value |
|-------|-------|
| **ID** | I-05.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | — |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5, 13 §13.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/sessions` (device, approx. time, current flag) and `DELETE …/sessions/{sid}`
- [x] 2. Settings › Account list
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `GET /users/<id>/sessions` (current flagged, newest activity first, no secrets) and `DELETE /users/<id>/sessions/<sid>` in `backend/src/auth/account.py`; revoked sessions' access tokens stop working immediately (sid check).
- FE: SessionsList in Settings › Security (readable 'Firefox on macOS' names, 'This device' badge; revoking this device logs out). Tests in test_account_security.py and AccountSecurity.test.js.

## Value

Users can see where they're logged in and sign out a lost device.

## Acceptance criteria

- [x] Revoked session can't refresh

