# E-10.04 · Billing collections

| Field | Value |
|-------|-------|
| **ID** | E-10.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.06 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Migration + models for `billing_customers`, `subscriptions`, `billing_events` (TTL 1 y), `plans_catalog`
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Stores customers, subscriptions, processed webhook events and the plan catalogue.

## Acceptance criteria

- [x] Indexes and models tested

