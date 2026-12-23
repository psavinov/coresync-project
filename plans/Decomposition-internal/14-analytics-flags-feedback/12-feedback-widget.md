# I-14.12 · In-app feedback widget

| Field | Value |
|-------|-------|
| **ID** | I-14.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-14.11 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Help menu: Send feedback / Report a bug / Request a feature; optional screenshot
- [x] 2. Attach version, route, locale, theme, request id (no extra PII)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** API `POST /api/v1/support/tickets` (`backend/src/support/controller.py`, signed in, 10/h per IP): type feedback/bug/feature, body, optional subject (default: first line), context filtered to the five keys, optional screenshot as a PNG/JPEG/WebP data URL ≤ 2 MB (`service.decode_screenshot`, magic bytes checked, 413 over ~2.8 MB). Screenshots live in the ticket's `attachments` (no new collection; excluded from admin list/detail); staff download them via `GET /api/v1/admin/tickets/<id>/attachments/<aid>` (audited `ticket.attachment`, nosniff, attachment disposition; added to the admin matrix). SPA: profile menu gets a "Help & feedback" section (Help center + the three kinds); `components/support/FeedbackDialog.js` (lazy from Header) sends version (`VITE_RELEASE`), pathname, `<html lang>`, `data-bs-theme`, and the last failed API request id (`getLastFailedRequestId()` in `util/api/client.js`); the screenshot is a file the user picks (no capture library: keeps the bundle small). Strings in en/ru/es `common.support`. Tests: `test_support_tickets.py` (widget section), `feedbackWidget.test.js`. Docs: runbook `support-tickets.md`, `docs/api/error-codes.md`. Not done: no mirror to a repository issue (optional in plans/14).

## Value

Users can send feedback, report a bug or request a feature without leaving the app.

## Acceptance criteria

- [x] Ticket created with metadata

