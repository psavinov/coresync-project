# I-05.09 · Delete account button with full cascade

| Field | Value |
|-------|-------|
| **ID** | I-05.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-05.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Settings › Account: confirm dialog with re-auth
- [x] 2. Extend `DELETE /users/{id}` to profiles, avatars, logs, reports, inbox
- [x] 3. Cascade test
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `DELETE /users/<id>` now re-authenticates (body `{password}`; Google-only accounts `{confirm_email}` → `WRONG_PASSWORD` / `CONFIRMATION_MISMATCH`), rate-limited 5 per 10 min, then `util/account_deletion.erase_user_data`: every user_id collection (values, goals, actions, action_logs, entity_changes, reminder_skips + legacy notifications, reminder_schedule, deliveries, consents, sessions, email_tokens, login_devices, schedules, reports), `profiles` by _id, analytics `events` by recomputing the HMAC actor for every stored salt, and the hashed user on `error_events` samples. `OWNED_COLLECTIONS` is gone; add new user-owned collections to `OWNED_BY_USER_ID`.
- User JSON carries `has_password`. FE: Settings › Security › `DeleteAccount` (confirm dialog, password or email field, logs out on success); `deleteAccountAPICall`.
- Avatars (object storage, I-05.11/12) and the inbox (I-08.02) must join the cascade when they land.
- Tests: `backend/test/test_account_deletion.py` (scans every collection for the id), FE `AccountSecurity.test.js`.

## Value

Users can delete their account themselves (GDPR right to erasure).

## Acceptance criteria

- [x] No documents with the user id remain after deletion

