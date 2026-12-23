# E-11.04 · Production mailboxes and feedback loops

| Field | Value |
|-------|-------|
| **ID** | E-11.04 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-11.02 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Bounces, Inbound |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Mailboxes support@, bounce, abuse/fbl@ with IMAP access
- [ ] 2. Register FBLs where offered (e.g. Yahoo, Microsoft SNDS)
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Bounces, complaints and support emails reach the jobs that process them.

## Acceptance criteria

- [ ] Jobs read production mailboxes

