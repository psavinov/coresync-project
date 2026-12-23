# E-10.20 · EU OSS VAT registration and quarterly filing (accountant)

| Field | Value |
|-------|-------|
| **ID** | E-10.20 |
| **Type** | Task |
| **Status** | ⬜ Not started |
| **Estimate** | accountant |
| **Depends on** | E-10.03 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.2 VAT |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Register for OSS; define quarterly export from Stripe reports for the accountant
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

VAT collected across the EU is declared correctly.

## Acceptance criteria

- [ ] First filing procedure documented


> **:** when the €10,000 cross-border B2C threshold is reached (Stripe Tax monitors it), register for the
> Union OSS (modelo 035), set `catalog.VAT_SCHEME = "oss_union"` and re-run `scripts.stripe_sync`. Optional later:
> ROI registration (modelo 036) to accept EU business VAT numbers with the reverse charge.
