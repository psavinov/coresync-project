# E-11.02 · Mail DNS: SPF, DKIM, DMARC, return-path

| Field | Value |
|-------|-------|
| **ID** | E-11.02 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.25 d |
| **Depends on** | E-11.01, E-00.04 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Domain setup |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. `mail.coresync.me` with SPF, DKIM, DMARC `p=quarantine` → later `reject`
- [ ] 2. Custom return-path for VERP
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Mailbox providers trust our mail, so it lands in the inbox.

## Acceptance criteria

- [ ] SPF/DKIM/DMARC all pass in received headers

