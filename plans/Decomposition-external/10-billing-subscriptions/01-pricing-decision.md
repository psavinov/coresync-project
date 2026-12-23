# E-10.01 · Decide pricing for Advanced (yearly-only vs €1.99/month)

| Field | Value |
|-------|-------|
| **ID** | E-10.01 |
| **Type** | Task |
| **Status** | 🟨 In progress |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.2 Fees, Takeaways |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Review the P&L sheet in `docs/` against Stripe fees
- [x] 2. Author decision recorded in an ADR
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Decided: Free and Premium only ($7.99 a month, $79.99 a year); Advanced is retired (I-07.15, `docs/billing.md`, which serves as the decision record). Left: check the P&L sheet against Stripe fees at these prices.

## Value

Avoids losing ~30 % of every €0.99 payment to fixed fees.

## Acceptance criteria

- [x] Price points per plan and interval agreed

