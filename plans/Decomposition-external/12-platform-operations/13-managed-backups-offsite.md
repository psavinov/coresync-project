# E-12.13 · Managed DB backups/PITR and off-site dumps

| Field | Value |
|-------|-------|
| **ID** | E-12.13 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.07, I-12.14 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Enable PITR; weekly encrypted `mongodump` to storage in another region (90-day retention)
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Data can be recovered after any failure (RPO ≤ 15 min, RTO ≤ 4 h).

## Acceptance criteria

- [ ] Backup job alerts on failure

