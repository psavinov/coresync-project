# E-12.09 · CD: staging on master, production on tag with approval

| Field | Value |
|-------|-------|
| **ID** | E-12.09 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 1 d |
| **Depends on** | E-12.05, E-12.07, I-12.06 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 Deploy |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. master → staging automatically; tag `vYYYY.MM.N` → production with manual approval
- [ ] 2. Migration one-off job before traffic switch
- [ ] 3. Smoke `/health/ready`; rollback on failure
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Shipping is safe and boring: migrations run first, smoke test, automatic rollback.

## Acceptance criteria

- [ ] Broken release rolls back automatically on staging

