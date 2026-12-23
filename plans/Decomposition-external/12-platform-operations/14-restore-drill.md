# E-12.14 · Restore drill into staging (quarterly)

| Field | Value |
|-------|-------|
| **ID** | E-12.14 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.13 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Restore latest backup into staging following the runbook; time it; apply deletion ledger
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Proves backups actually restore, and how long it takes.

## Acceptance criteria

- [ ] Drill log with timings in `infra/runbooks/`

