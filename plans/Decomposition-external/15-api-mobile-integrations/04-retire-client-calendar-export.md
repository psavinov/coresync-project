# E-15.04 · Retire the client-side Google Calendar export

| Field | Value |
|-------|-------|
| **ID** | E-15.04 |
| **Type** | Task |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-15.02 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Remove FE export code; migrate users to the new connect flow
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

One reliable integration instead of a fragile client-side one.

## Acceptance criteria

- [ ] No client-side Google token handling remains

