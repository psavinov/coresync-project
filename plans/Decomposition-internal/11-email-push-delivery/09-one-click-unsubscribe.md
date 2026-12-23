# I-11.09 · One-click unsubscribe and List-Unsubscribe headers

| Field | Value |
|-------|-------|
| **ID** | I-11.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-11.01 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Unsubscribe |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Signed per-category links; `List-Unsubscribe` + `List-Unsubscribe-Post` headers
- [x] 2. Endpoint updates preferences; confirmation page
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/email_delivery/unsubscribe.py`: non-expiring signed tokens per (user, category) for `marketing / digest / reminders / product` only; `headers(user_id, category)` → `List-Unsubscribe` + `List-Unsubscribe-Post` ({} for transactional/security/alert); `wants(user, category)` for senders (transactional always true); `apply` sets `users.email_preferences.<cat> = false` (+ marketing consent withdrawal, source `unsubscribe_link`).
- `controller/unsubscribe_controller.py`: `GET /email/unsubscribe?t=` confirmation page (never unsubscribes: link scanners), `POST` one-click (RFC 8058) → confirmation page. New config `API_BASE_URL` (falls back to `APP_BASE_URL`).
- Not done here: senders of digests (I-11.08) must pass `headers=unsubscribe.headers(...)` and check `wants()`; the Settings UI for `email_preferences` comes with I-08.05. Pages are EN only.
- Tests: `backend/test/test_unsubscribe.py`.

## Value

Users can stop non-transactional emails with one click, without logging in (Gmail/Yahoo bulk-sender rules).

## Acceptance criteria

- [x] Transactional emails can't be unsubscribed

