# E-10.10 · Daily reconciliation job

| Field | Value |
|-------|-------|
| **ID** | E-10.10 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | E-10.09, I-12.08 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Compare Stripe subscriptions with role assignments; fix and alert on drift
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Missed webhooks can't leave a paying user without access (or a cancelled one with it).

## Acceptance criteria

- [x] Injected drift is corrected

