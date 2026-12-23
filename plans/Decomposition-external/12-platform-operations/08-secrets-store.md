# E-12.08 · Secrets in the platform secret store

| Field | Value |
|-------|-------|
| **ID** | E-12.08 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-12.07 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.3, 00 §5.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Move all secrets (JWT, Google, SMTP, VAPID, Stripe) to the store; reference from IaC
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Secrets never live in images, repos or logs.

## Acceptance criteria

- [ ] `.env.example` documents names only

