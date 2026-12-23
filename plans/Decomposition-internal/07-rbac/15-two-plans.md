# I-07.15 · Two plans: Free and Premium

| Field | Value |
|-------|-------|
| **ID** | I-07.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-07.04 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Retire Advanced: catalogue, roles, upgrades, texts, Stripe sync
- [x] 2. Migration moves Advanced holders to Premium
- [x] 3. Webhooks leave the plan lists (the API stays)
- [x] 4. Tests, test plans, docs
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. Holders get Premium by migration 0073 (same source and expiry); an admin-edited Advanced role that gives more is kept. Old subscriptions keep their price and count as Premium. Run scripts.stripe_sync once per Stripe account after deploying to archive the old product. Real Stripe not touched.

## Value

Three plans are hard to explain before anything is sold. Webhooks are listed as a benefit without a screen to set them up.

## Acceptance criteria

- [x] Nobody loses a feature they have
- [x] Pricing shows two plans
