# E-00.04 · Domain and DNS setup

| Field | Value |
|-------|-------|
| **ID** | E-00.04 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-00.02 |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §5.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. DNS zone (e.g. Cloudflare DNS free) with records for SPA, API, staging
- [ ] 2. TLS certificates via the platform
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

`coresync.me`, `api.coresync.me` and staging hostnames resolve with TLS.

## Acceptance criteria

- [ ] All hostnames serve valid TLS

