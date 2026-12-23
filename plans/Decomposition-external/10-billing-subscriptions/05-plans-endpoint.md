# E-10.05 · `GET /billing/plans`

| Field | Value |
|-------|-------|
| **ID** | E-10.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | E-10.04, E-10.02 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Public endpoint from `plans_catalog` + Stripe prices (cached)
- [x] 2. Localized names; VAT-inclusive display
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

The pricing page shows live, localized plans and prices.

## Acceptance criteria

- [x] Cached; tests with Stripe mocks

