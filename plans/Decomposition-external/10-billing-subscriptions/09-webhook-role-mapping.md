# E-10.09 · Map subscription events to RBAC roles

| Field | Value |
|-------|-------|
| **ID** | E-10.09 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | E-10.08, I-07.10 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3, 07 §7.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Active/trialing → upsert `billing` role assignment with `expires_at = period_end + 3 d`
- [x] 2. `past_due` keeps role during grace + dunning email; canceled/unpaid → expire
- [x] 3. Only `assignable_by_billing` roles; never from `success_url`
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Paying users get their tier automatically; failed or cancelled payments end it gracefully.

## Acceptance criteria

- [x] Each event type → correct role state (tests)

