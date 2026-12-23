# E-15.11 · App Store subscriptions (Server API + Notifications v2)

| Field | Value |
|-------|-------|
| **ID** | E-15.11 |
| **Type** | Story |
| **Status** | ⬜ Not started |
| **Estimate** | 3 d |
| **Depends on** | E-15.07, E-10.09 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.2 In-app purchases |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. StoreKit products; App Store Server Notifications v2 endpoint; `store_subscriptions` → role assignments
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

iOS users can subscribe in-app; entitlements map to the same roles as Stripe.

## Acceptance criteria

- [ ] Sandbox purchase grants the role

