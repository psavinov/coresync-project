# E-11.01 · Production mail server (Postfix + OpenDKIM) with PTR

| Field | Value |
|-------|-------|
| **ID** | E-11.01 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 1 d |
| **Depends on** | I-11.14, E-00.02 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Deploy the mail container on a host with a static IP
- [ ] 2. Set reverse DNS (PTR)
- [ ] 3. Production DKIM keys in the secret store
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Transactional emails (verification, reset, reminders) actually leave our infrastructure.

## Acceptance criteria

- [ ] Test email accepted by Gmail with DKIM pass

