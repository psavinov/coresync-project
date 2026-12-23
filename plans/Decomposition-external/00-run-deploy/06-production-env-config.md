# E-00.06 · Production environment configuration

| Field | Value |
|-------|-------|
| **ID** | E-00.06 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-12.08 |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §5.2 #5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. `DEV_MODE=false`, rotated secrets, `CORS_ORIGINS=https://coresync.me`, `COOKIE_DOMAIN`, `TRUST_PROXY=true`, `DEFAULT_TIMEZONE=Europe/Madrid`
- [ ] 2. Startup config validation passes
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Production runs with secure settings (no dev defaults).

## Acceptance criteria

- [ ] Secure cookies set on prod; CORS restricted

