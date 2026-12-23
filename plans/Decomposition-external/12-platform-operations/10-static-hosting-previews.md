# E-12.10 · Static SPA hosting, CDN invalidation, PR previews

| Field | Value |
|-------|-------|
| **ID** | E-12.10 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.09 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Upload build + CDN invalidation in CD
- [ ] 2. Preview environments per PR
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

The frontend is served from a CDN, and each PR gets a preview URL against staging.

## Acceptance criteria

- [ ] Preview URL posted on PRs

