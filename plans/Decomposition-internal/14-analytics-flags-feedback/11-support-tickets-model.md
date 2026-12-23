# I-14.11 · `support_tickets` model and admin API

| Field | Value |
|-------|-------|
| **ID** | I-14.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-07.09 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collection + admin API (list, status, assignee, reply → email via EmailSender)
- [x] 2. Audit-logged lookups
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/support/`: `service.py` (`support_tickets` doc: ref T+5 chars, user_id/email/name, type feedback/bug/feature/support, source widget/email/admin, status open/pending/resolved/closed, assignee, context limited to app_version/route/locale/theme/request_id, messages; `create_ticket` links the account by email, for I-14.12 and I-11.13; `send_reply`), `admin_controller.py` (list with filters + `next_before`, detail, PATCH status/assignee (staff only), POST replies → `support_reply` email in the user's language with Reply-To SUPPORT_EMAIL (new config, default support@<EMAIL_FROM domain>), status → pending). Audit: `ticket.view`, `ticket.lookup` (filter by email/user_id), `ticket.update`, `ticket.reply`; never message text. `email_delivery.outbox` takes optional `headers`. New email template `support_reply` (en/ru/es, MJML + txt, snapshots, dev sample params). Migration **0037_support_tickets**; collection in OWNED_BY_USER_ID (exported, erased with the account). Verified live: a reply sent through SMTP arrived in Mailpit with Reply-To. Tests `backend/test/test_support_tickets.py`; admin matrix covers the routes. Docs: `docs/runbooks/support-tickets.md`, retention table, `.env.example`. No admin UI.

## Value

Feedback and support requests land in one place with status and assignee.

## Acceptance criteria

- [x] Reply arrives in Mailpit

