# I-11.05 · Security alert emails (new login, password changed)

| Field | Value |
|-------|-------|
| **ID** | I-11.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-11.04 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.1, 13 §13.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Send on new device/session login and on password change
- [x] 2. Include time, approximate device, link to sessions page
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/auth/security_alerts.py`: devices remembered per user in `login_devices` (UA hash, 180-day TTL, migration 0005); every new session (password/Google/Facebook login via `session_response`) calls `on_login` → `new_login` email for an unknown device (first device and the sign-up device are silent; refresh isn't a login). Password-changed alert is sent by `set_password()` (I-05.06/07).
- Links point to /settings/security (FE Settings › Security tab). Tests: `backend/test/test_security_alerts.py`; email snapshots refreshed.

## Value

Users learn immediately if someone logs into their account or changes the password.

## Acceptance criteria

- [x] Mailpit receives the email in the user's language

