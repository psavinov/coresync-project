# OI-011 · Privacy-request age gauges have no source (export and erasure are synchronous)

| Field | Value |
|-------|-------|
| **ID** | OI-011 |
| **Type** | Observability item |
| **Status** | ⬜ Open |
| **Priority** | Could |
| **Area** | Metrics · Privacy |
| **Found in** | OB-12 |
| **Related tasks** | OB-10, OB-12, OB-14, OB-18, BR-20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the monitoring stack (test, query or dashboard check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in OB-12. Gauges not declared; the reason is in `docs/privacy/business-metrics.md` §11 and `docs/observability/metrics.md`.

## Gap

The catalog (§2.2-B) and the OB-10 beta-exit mapping (§9, "Are privacy requests on time?") use
`coresync_privacy_erasure_oldest_pending_age_seconds` and `coresync_privacy_export_oldest_pending_age_seconds`, plus
`users_by_state{deletion_pending}`. There's nothing to measure: `DELETE /users/<id>` erases right away
(`controller/user_controller.py`), `GET /users/<id>/export` builds the zip in the request, and the deletion ledger
only records erasures that already happened. No request is ever pending. A request that arrives another way
(e-mail to support) is a support ticket of type `support`, not a privacy request the system knows about.

Today's SLA signal is `coresync_privacy_requests_total{kind,outcome="failed"}` (OB-11). A failed self-service request
leaves the user to retry or write to support.

## Proposal

- Now: OB-14 alerts on `increase(coresync_privacy_requests_total{outcome="failed"}[1h]) > 0`. The OB-18 "Beta exit"
  panel shows failed requests over 30 days instead of the oldest pending age. BR-20's "never above 30 days" is met by
  design while both flows stay synchronous.
- Later, only if export or erasure becomes asynchronous (large exports by e-mail, a grace period before erasure)
  or support-desk privacy requests get their own ticket type: add the two age gauges to the exporter (one view on
  the new pending collection, ~2 series).

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [ ] OB-14 / OB-18 use the failed-request counter for the privacy SLA, and BR-20 says so
- [ ] If a pending state is ever added, the age gauges exist and are alerted at 25 days
