# E-10.07 · Customer portal session

| Field | Value |
|-------|-------|
| **ID** | E-10.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | E-10.06 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /billing/portal-session`; configure portal (cancel flow as easy as sign-up)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Users manage payment methods, invoices, plan changes and cancellation themselves.

## Acceptance criteria

- [x] Cancel via portal works in test mode

