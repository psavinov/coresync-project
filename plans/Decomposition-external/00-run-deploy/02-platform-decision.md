# E-00.02 · Choose the hosting platform (ADR) and apply for credits

| Field | Value |
|-------|-------|
| **ID** | E-00.02 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §5.4–5.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Write `docs/adr/0001-hosting-platform.md` comparing DO / Azure / AWS from §5.4–5.5
- [ ] 2. Check startup credit programmes and apply
- [ ] 3. Record the decision and region
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Locks the deployment target (recommended: DigitalOcean App Platform, FRA1/AMS3) so IaC, CI/CD and budgets can be built.

## Acceptance criteria

- [ ] ADR accepted by both founders

