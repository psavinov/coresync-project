# I-11.10 · Bounce handling (VERP + DSN parser)

| Field | Value |
|-------|-------|
| **ID** | I-11.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-11.01, I-12.08 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Bounces |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. VERP return-path `bounce+<token>@…`
- [x] 2. Job reading a bounce mailbox over IMAP (GreenMail container locally) and parsing DSNs
- [x] 3. Mark `undeliverable`; tests with sample DSNs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/email_delivery/bounces.py`: `verp_address(user_id)` = `bounce+<id>.<hmac10>@<BOUNCE_DOMAIN or EMAIL_FROM domain>`, `user_from_verp`, `parse_dsn` (multipart/report → per-recipient action/status/diagnostic; hard = failed + 5.x.x), `apply_bounce` (hard → `users.email_status = "undeliverable"` + `last_bounce`; soft counted, 5 in a row → undeliverable; falls back to the recipient address without VERP), `read_mailbox(db, imap)` (UNSEEN → process → delete).
- Sending: `EmailMessage.return_path` is the SMTP envelope sender; the outbox looks the recipient up, skips undeliverable addresses and sets the VERP path for known users. Changing the email (PATCH /users/<id>) resets `email_status` and `soft_bounces`.
- Job `jobs/bounces.py` `read_bounce_mailbox` every 5 min (scheduler), no-op without `BOUNCE_IMAP_HOST`. GreenMail service in docker-compose (`--profile mail`, IMAP :3143). New env vars in `.env.example`.
- Tests: `backend/test/test_bounces.py` (sample Postfix DSNs, fake IMAP). The in-app banner is I-11.12; complaints I-11.11.

## Value

Dead addresses stop receiving mail and the user is asked to fix their email, protecting sender reputation.

## Acceptance criteria

- [x] Hard bounce stops further sends

