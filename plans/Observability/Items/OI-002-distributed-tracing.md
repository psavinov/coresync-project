# OI-002 · Distributed tracing (OpenTelemetry) is out of scope

| Field | Value |
|-------|-------|
| **ID** | OI-002 |
| **Type** | Observability item |
| **Status** | ⚪ Deferred |
| **Priority** | Could |
| **Area** | Ops |
| **Found in** | OB-03 |
| **Related tasks** | OB-03, BR-04, SR-19 |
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

Slow requests can be located by route and metric but not followed across api, Mongo, Redis and worker.

## Proposal

OpenTelemetry SDK + Tempo, sampled at 1 %. About 2 d. Needs the request-id propagation checked in BR-04 first.

## Decision (only for ⚪ Deferred)

Per-route latency and Mongo command metrics are enough for the beta. Revisit after the first performance incident.

## Acceptance criteria

- [ ] Decision recorded and the linked task updated
