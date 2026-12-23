# E-11.03 · IP warm-up, blocklist monitoring and seed-list checks

| Field | Value |
|-------|-------|
| **ID** | E-11.03 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-11.02 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3, §11.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Gradual volume ramp plan
- [ ] 2. Blocklist monitoring
- [ ] 3. Seed-list tests (Gmail, Outlook, Yahoo, iCloud)
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Deliverability is proven before launch (bounce < 2 %, complaints < 0.1 %).

## Acceptance criteria

- [ ] Inbox placement on all seed providers

