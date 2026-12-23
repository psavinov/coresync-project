# E-12.04 · CI: lint, test and security stages

| Field | Value |
|-------|-------|
| **ID** | E-12.04 |
| **Type** | Technical |
| **Status** | 🟨 In progress |
| **Estimate** | 1 d |
| **Depends on** | E-12.02, I-12.16 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Extend existing `ci.yml`: ruff, pytest+coverage, eslint, stylelint, vitest, i18n parity, pip-audit, Bandit, npm audit, gitleaks
- [x] 2. Pin actions by SHA; least-privilege tokens
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `.github/workflows/ci.yml` runs `make check` with actions pinned by SHA and a read-only token (SF-026). Left: confirm a green run on GitHub, and make the check required for merging (needs branch protection, E-12.02).

## Value

Every PR runs the same checks as `make check` automatically.

## Acceptance criteria

- [ ] A failing check blocks merge

