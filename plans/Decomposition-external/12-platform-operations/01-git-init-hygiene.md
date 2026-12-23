# E-12.01 · Initialise git with hygiene and a secret scan

| Field | Value |
|-------|-------|
| **ID** | E-12.01 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. `git init`; root `.gitignore`/`.gitattributes`
- [ ] 2. Delete `.DS_Store`, `docs/.~lock*`, stale `backend/src/frontend` build
- [ ] 3. gitleaks scan before the first commit; first commit
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

The code gets version history, without leaking old secrets or junk files.

## Acceptance criteria

- [ ] gitleaks reports nothing

