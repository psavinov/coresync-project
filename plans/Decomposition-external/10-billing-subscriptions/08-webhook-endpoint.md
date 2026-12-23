# E-10.08 · Webhook endpoint with signature and idempotency

| Field | Value |
|-------|-------|
| **ID** | E-10.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | E-10.04 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 Webhook handling |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /billing/webhook` raw body + `STRIPE_WEBHOOK_SECRET` verification; no auth/CSRF
- [x] 2. Store event id first; quick 2xx; heavy work to a job
- [x] 3. Local testing with Stripe CLI `listen --forward-to`
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Billing events are received securely and processed exactly once.

## Acceptance criteria

- [x] Bad signature → 400
- [x] Duplicate event → no-op

