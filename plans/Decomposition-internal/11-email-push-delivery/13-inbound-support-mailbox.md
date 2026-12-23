# I-11.13 · Inbound support mailbox → tickets

| Field | Value |
|-------|-------|
| **ID** | I-11.13 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-14.11 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Inbound, 14 §14.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. IMAP polling job (GreenMail locally) creating `support_tickets`
- [x] 2. Threading by Message-ID/References
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/support/inbound.py` (parse, quote stripping, HTML→text, threading, filing, `read_mailbox`) + job `jobs/support_mailbox.read_support_mailbox` (every 5 min, `SUPPORT_IMAP_*` config, no-op without host; `jobs/bounces.connect` now takes a config prefix). Threading: our staff replies now carry `Message-ID: <support.<ticket>.<msg>@<support domain>>` plus In-Reply-To/References to the user's latest email (`service.send_reply(message_id=…)`; `EmailMessage.to_mime` lets a caller's header replace the generated Message-ID); inbound matches that, any stored `messages.message_id`, or `[#ref]` in the subject, and only when the sender is the ticket's address (else a new ticket). Closed tickets aren't reopened; pending/resolved reopen. Auto-replies, bulk, mailer-daemon and our own addresses are ignored; duplicate Message-IDs skipped; attachments counted, not kept. Index `messages.message_id` in migration **0038_support_threads**. GreenMail gets a `support` user in compose. Tests: `backend/test/test_support_mailbox.py` (full reply round trip through the admin API). Not verified against a live GreenMail: the image isn't pulled and Docker is short on disk (fake IMAP only, same as the bounce reader's tests). Docs: support runbook, local-development, secret-rotation, `.env.example`.

## Value

Emails to support@ become tickets automatically.

## Acceptance criteria

- [x] Replies append to the same ticket

