# E-10.13 · Settings › Subscription

| Field | Value |
|-------|-------|
| **ID** | E-10.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | E-10.07 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/subscription`; tab with plan, renewal, Manage billing, cancel/resume state, past-due banner
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Users see their plan, renewal date and status, and can manage billing.

## Acceptance criteria

- [x] States render for active, trialing, past_due, canceled

