# E-12.06 · CI: E2E, visual regression and axe

| Field | Value |
|-------|-------|
| **ID** | E-12.06 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.04, I-12.15 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 E2E |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Run compose stack + Playwright in CI; upload reports; visual + axe suites
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

User journeys, layouts per locale/theme and accessibility are checked on every PR.

## Acceptance criteria

- [ ] Suite runs < 15 minutes in CI

