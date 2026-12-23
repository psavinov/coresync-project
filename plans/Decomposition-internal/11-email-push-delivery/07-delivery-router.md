# I-11.07 · Delivery router job

| Field | Value |
|-------|-------|
| **ID** | I-11.07 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-11.06, I-08.03, I-08.05, I-12.08 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Channel decision: preferences × quiet hours × presence (skip if read within 2 min) × caps
- [x] 2. Retries with backoff, dead-letter after N attempts
- [x] 3. Unit tests for the decision matrix
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/router.py`: pure `decide(notification, prefs, user, local_now, seen, has_push_device, recent_pushes)` → per channel `send` / `digest:<daily|weekly>` / `defer` (quiet hours; security ignores them) / `skip:<off|seen|no_device|undeliverable|opted_out|rate_capped>`; `route()` applies it via idempotent `deliveries` (new `deliveries.defer`, `due_retries`; pending deliveries honour `next_attempt_at`); `attempt()` sends with backoff / dead-letter; `run()` routes inbox items older than the 2-min presence window (`routed_at`) and due retries. Email categories: security, reminders, marketing (system.notice), digest (others).
- Email sender: template `reminder_due` (EN + RU/ES — native review needed) with unsubscribe headers and VERP; other types go through digests (I-11.08). Push has no sender yet (`SENDERS`; Web Push with I-04.24): without `users.push_subscriptions` it's `skip:no_device`.
- Job `jobs/delivery.route_notifications` every minute.
- Tests: `backend/test/test_delivery_router.py`.

## Value

Decides, per notification, whether to send email (and later push) based on preferences, quiet hours and whether the user already saw it in-app.

## Acceptance criteria

- [x] Matrix tests cover every row of §11.1 (billing has no notification type yet)

