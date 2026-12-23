# E-12.07 · Infrastructure as code: staging and production

| Field | Value |
|-------|-------|
| **ID** | E-12.07 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 2 d |
| **Depends on** | E-00.02 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. `infra/` App Spec / Terraform / Bicep for api, events, worker, frontend, MongoDB, Redis, storage
- [ ] 2. Staging smaller sizes; EU region
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Environments are reproducible and reviewed like code; no manual console changes.

## Acceptance criteria

- [ ] Staging created from scratch by one command

