# E-10.03 · EU VAT via manual tax rates (in-house table)

| Field | Value |
|-------|-------|
| **ID** | E-10.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | E-10.02 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.2 VAT |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `vat_rates` table in the repo (EU standard rates)
- [x] 2. Sync script creating Stripe tax rates; applied by customer country
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Correct VAT per EU country without paying for Stripe Tax.

## Acceptance criteria

- [x] Spanish customer charged 21 %


> **owner decision:** Stripe Tax instead of manual rates (dynamic tax rates are deprecated and can't tell
> the Canary Islands, Ceuta and Melilla apart). Spain registered as `small_seller` (Spanish IVA 21 % on all EU
> consumer sales under €10k), consumers only (no VAT-number collection until ROI registration). See
> `docs/billing.md` › VAT; verified per location by `scripts.stripe_lifecycle --scenario tax`.
