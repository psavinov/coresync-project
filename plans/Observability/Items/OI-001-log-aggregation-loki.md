# OI-001 · Log aggregation and search for admins (Loki) is out of scope

| Field | Value |
|-------|-------|
| **ID** | OI-001 |
| **Type** | Observability item |
| **Status** | ⚪ Deferred |
| **Priority** | Could |
| **Area** | Ops |
| **Found in** | OB-19 |
| **Related tasks** | OB-19, BR-04, SR-19 |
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

Logs are structured JSON with request ids and redaction (I-12.11) but only readable with `docker logs`; admins can't search them from Grafana.

## Proposal

Add Loki + Grafana Alloy (self-hosted, digest-pinned) with 14-day retention and label set `service`, `level` only; link request ids from dashboards. About 1.5 d plus a privacy review of what logs may hold (SR-20).

## Decision (only for ⚪ Deferred)

Metrics and alerts cover the beta's questions; logs are read on demand. Revisit after wave 1 or when an incident needed log search. Accepted by: owner (to confirm).

## Acceptance criteria

- [ ] Decision recorded and the linked task updated
