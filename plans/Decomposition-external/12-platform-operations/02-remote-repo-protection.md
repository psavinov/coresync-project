# E-12.02 · Private remote repository with branch protection

| Field | Value |
|-------|-------|
| **ID** | E-12.02 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-12.01 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Create private repo (GitHub, or self-hosted Forgejo/Gitea)
- [ ] 2. Branch protection: PR + 1 review + green CI
- [ ] 3. `CODEOWNERS`, PR template (tests, i18n keys, a11y, migration, docs), Conventional Commits
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Work is backed up and every change goes through a reviewed PR with green CI.

## Acceptance criteria

- [ ] Direct pushes to main blocked

