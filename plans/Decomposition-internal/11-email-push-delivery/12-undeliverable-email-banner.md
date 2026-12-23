# I-11.12 · In-app banner for undeliverable email

| Field | Value |
|-------|-------|
| **ID** | I-11.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-11.10 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Banner with link to Settings › Account when flagged
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. BE: user JSON carries `email_status` (`undeliverable` / `unverified_fix` / null). Changing the email after a bounce sets `unverified_fix` (sendable, so the confirmation mail goes out); `POST /auth/verify-email` unsets `email_status`.
- FE `components/shell/EmailBanner.js` in the app shell (Bootstrap alert, `role=status`, "Update email" → `/settings`); copy `common:email_banner.*`.
- Tests: `test_banner_flag_stays_until_the_new_address_is_verified` (BE), `__tests__/components/emailBanner.test.js`.

## Value

Users whose email bounces are prompted to correct it, so they don't miss resets and reminders.

## Acceptance criteria

- [x] Banner disappears after verified change

