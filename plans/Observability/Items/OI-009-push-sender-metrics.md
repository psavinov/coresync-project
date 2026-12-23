# OI-009 · `coresync_push_total` has no emit point: there is no push sender yet

| Field | Value |
|-------|-------|
| **ID** | OI-009 |
| **Type** | Observability item |
| **Status** | ⬜ Open |
| **Priority** | Should |
| **Area** | Metrics |
| **Found in** | OB-06 |
| **Related tasks** | OB-06, plan 15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [ ] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the monitoring stack (test, query or dashboard check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- No longer blocked: the Web Push sender exists (`backend/src/web_push`, I-11.15), but it doesn't count into `coresync_push_total` yet, so the counter stays at zero. Next: count each outcome there. FCM/APNs senders come later (E-15.06).

## Gap

`devices/service.py` registers push tokens but nothing sends a push yet ("the future push sender (FCM/APNs) reads only `devices`"). The counter `coresync_push_total{outcome}` (sent, invalid_token_removed, failed, rate_limited) is declared and documented but stays at zero.

## Proposal

When the sender lands: count `sent`, `failed` and `rate_limited` at its single send function, `invalid_token_removed` where a dead token is dropped, and add the panel to the delivery dashboard (OB-17). No labels beyond `outcome` (never token, platform or user). About 0.25 d.

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [ ] The sender increments `coresync_push_total` for each outcome
- [ ] A test drops an invalid token and sees `invalid_token_removed`
- [ ] OB-17 shows push outcomes
