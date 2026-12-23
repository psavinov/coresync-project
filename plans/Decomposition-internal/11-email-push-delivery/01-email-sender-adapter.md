# I-11.01 · `EmailSender` adapter with SMTP backend

| Field | Value |
|-------|-------|
| **ID** | I-11.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.03 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Sending |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `EmailSender.send(template, to, lang, params)` + SMTP backend (`smtplib`, TLS options)
- [x] 2. Config via env; console backend for tests
- [x] 3. Integration test against Mailpit
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: package `backend/src/email_delivery/` (`sender.py`: EmailMessage → MIME multipart, EmailSender with `send_message()` and `send(template, to, lang, params)` hook for I-11.02; SmtpBackend starttls/ssl/none, ConsoleBackend, MemoryBackend; `get_email_sender(app)` from EMAIL_BACKEND / EMAIL_FROM / SMTP_* config). Compose api env sets SMTP_SECURITY=none for Mailpit.
- Tests: `backend/test/test_email_sender.py`; Mailpit integration test runs with `MAILPIT_URL=http://localhost:8025 SMTP_HOST=localhost SMTP_PORT=1025 pytest -k mailpit` (verified passing).

## Value

The app can send email through any SMTP server (Mailpit locally, our own server in production) with one interface.

## Acceptance criteria

- [x] Switching backend is configuration only

