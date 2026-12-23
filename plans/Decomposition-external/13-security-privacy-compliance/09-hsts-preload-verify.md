# E-13.09 · HSTS preload and header verification on production

| Field | Value |
|-------|-------|
| **ID** | E-13.09 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-12.09, I-13.02 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Verify headers on prod domains; submit to hstspreload.org after a stable period
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Browsers always use HTTPS for CoreSync.

## Acceptance criteria

- [ ] Security headers grade A on prod

