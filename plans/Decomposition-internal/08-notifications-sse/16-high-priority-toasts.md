# I-08.16 · Toasts for high-priority notifications

| Field | Value |
|-------|-------|
| **ID** | I-08.16 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-08.15, I-04.04 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.5 UI |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Toast for `high` priority with `aria-live="polite"`
- [x] 2. Respect quiet hours preference
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `components/NotificationToasts.js` (mounted in AppShell): `priority: high` notifications → `toast.info(text)` in the toast region (`aria-live="polite"`), only in a visible tab, once per id across tabs (`claimToast` in localStorage, last 50 ids), never during quiet hours from `GET notification-preferences` (security alerts always). Text helper `notificationText` shared with the inbox.
- Tests: `__tests__/components/notificationToasts.test.js`.

## Value

Due reminders and new invites pop up politely, accessible to screen readers.

## Acceptance criteria

- [x] One toast per notification even with several tabs

