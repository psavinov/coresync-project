# E-10.17 · Trials and coupons

| Field | Value |
|-------|-------|
| **ID** | E-10.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | E-10.06, I-14.10 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Implement chosen trial type (with/without card); A/B via experiments
- [x] 2. Coupon support in checkout
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Premium has a 14-day trial that collects a card, one per address (SF-042). The A/B part was dropped with the experiments module (I-14.18).

## Value

Users can try Premium for 14 days; students and regions get discounts.

## Acceptance criteria

- [x] Trial converts as designed in test clocks

