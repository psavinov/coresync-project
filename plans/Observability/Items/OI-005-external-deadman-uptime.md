# OI-005 · Independent uptime check and dead-man switch outside our own stack

| Field | Value |
|-------|-------|
| **ID** | OI-005 |
| **Type** | Observability item |
| **Status** | ⬜ Open |
| **Priority** | Should |
| **Area** | Ops |
| **Found in** | OB-20 |
| **Related tasks** | OB-20, BR-04, SR-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [ ] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the monitoring stack (test, query or dashboard check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Gap

If the ops machine or Prometheus dies, nobody is told. Alertmanager can't alert about its own host.

## Proposal

Always-firing `Watchdog` alert sent to an external dead-man service, plus Uptime Kuma (or a provider's uptime check) at another provider hitting `/health/ready` (deployment plan C14). Needs the owner's choice of service (free tier or self-hosted).

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [ ] Decision recorded and the linked task updated
