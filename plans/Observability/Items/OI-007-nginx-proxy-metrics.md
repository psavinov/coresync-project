# OI-007 · nginx proxy metrics: probes and API metrics are enough for now

| Field | Value |
|-------|-------|
| **ID** | OI-007 |
| **Type** | Observability item |
| **Status** | ✅ Done |
| **Priority** | Could |
| **Area** | Metrics |
| **Found in** | OB-08 |
| **Related tasks** | OB-08, OB-20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the monitoring stack (test, query or dashboard check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Decision recorded; nothing to build.

## Gap

The proxy (nginx) exports nothing; request rate and errors at the edge are invisible if a request never reaches the app.

## Proposal

Decision (OB-08): no `nginx-prometheus-exporter` at tier 1. The blackbox probes of the proxy `/health/ready`, the SPA and the API plus the app's own RED metrics (and the proxy access log) answer "is the edge up and serving". Revisit when a CDN/WAF sits in front or the proxy gets rate-limit rules whose hits we want to count: then add `stub_status` on an internal port and the exporter (≈ 0.25 d, ≈ 20 series).

## Decision (only for ⚪ Deferred)

Why it can wait · until when · accepted by.

## Acceptance criteria

- [x] Decision recorded in the OB-08 summary
