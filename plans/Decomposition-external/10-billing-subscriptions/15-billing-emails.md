# E-10.15 · Dunning, receipt and trial-ending emails

| Field | Value |
|-------|-------|
| **ID** | E-10.15 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | E-10.09, I-11.04 |
| **Source** | [`10-billing-subscriptions.md`](../../10-billing-subscriptions.md) §10.7 phase 4, 11 §11.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Templates en/ru/es; triggered from webhook processing
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Users are told about failed payments and trial endings in their language.

## Acceptance criteria

- [x] Failed test payment sends a dunning email

