# E-10.06 · Checkout session

| Field | Value |
|-------|-------|
| **ID** | E-10.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | E-10.05 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /billing/checkout-session {plan, interval, coupon?}`; lazy customer; `client_reference_id`
- [x] 2. Withdrawal-right consent checkbox
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Users can upgrade through Stripe's hosted page; no card data touches our servers.

## Acceptance criteria

- [x] Test checkout completes in Stripe test mode

