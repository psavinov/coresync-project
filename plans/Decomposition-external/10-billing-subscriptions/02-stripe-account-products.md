# E-10.02 · Stripe account, products and prices

| Field | Value |
|-------|-------|
| **ID** | E-10.02 |
| **Type** | Technical |
| **Status** | 🟨 In progress |
| **Estimate** | 0.5 d |
| **Depends on** | E-10.01 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.2, §10.7 phase 1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Create Stripe account (test + live), products, prices with currency options
- [ ] 2. Enable Checkout methods (cards, Apple/Google Pay, SEPA, Bizum where available)
- [ ] 3. Store keys in the secret store
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- The sandbox account works, and `scripts.stripe_sync` creates the products and prices. Left: the live account, payment methods and live keys.

## Value

Payments can be taken in EUR (plus currency options) for Advanced and Premium.

## Acceptance criteria

- [x] Test-mode prices visible via API

