# I-11.04 · Transactional templates (en/ru/es)

| Field | Value |
|-------|-------|
| **ID** | I-11.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-11.02, I-01.05 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Templates: verify email, reset password, confirm email change, new login, password changed
- [x] 2. Language from `users.language`
- [x] 3. Copy follows the tone guide
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: templates verify_email, reset_password, confirm_email_change, new_login, password_changed × en/ru/es in `backend/email-templates/src/` (compiled into `src/email_delivery/compiled/`); the `example` template was removed. Sample params for previews in `controller/dev_email_controller.py`.
- Tests: 15 snapshots in `backend/test/snapshots/email/`, all languages present (no fallback), links rendered in text + HTML. RU/ES copy follows docs/i18n/glossary.md but still needs native-speaker review (see I-01.15/16).

## Value

Verification, password reset, email change and security alert emails exist in all three languages.

## Acceptance criteria

- [x] Every template renders in 3 languages (snapshot tests)

