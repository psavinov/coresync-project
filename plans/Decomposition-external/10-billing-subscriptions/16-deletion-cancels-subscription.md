# E-10.16 · Account deletion cancels the subscription

| Field | Value |
|-------|-------|
| **ID** | E-10.16 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | E-10.09, I-05.09 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Cancel immediately on deletion (refund policy per terms); keep invoices in Stripe as legally required
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Deleting an account never leaves a running charge.

## Acceptance criteria

- [x] Test-mode deletion cancels subscription

