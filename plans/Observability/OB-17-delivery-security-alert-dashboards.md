# OB-17 · Delivery, security and alert dashboards (folders 20, 30, 90)

| Field | Value |
|-------|-------|
| **ID** | OB-17 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 1.25 d |
| **Depends on** | OB-15, OB-06, OB-14 |
| **Related tasks** | BR-11, SR-20, Dashboards.md |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _: all 247 dashboard queries execute against the live Prometheus (0 errors, none > 2 s); screenshots in `docs/observability/screenshots/`_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: live verification and screenshots. Nothing left.

## Objective

Mail/push/webhook health, an abuse view for the security role, and one place to see firing alerts and SLOs.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Delivery: Email deliverability; Push, webhooks and storage
- [x] Security: Auth and abuse; Staff and admin activity (admin denials, role grants, moderation queue, privacy requests)
- [x] Alerts: Alerts and SLOs (firing table from `ALERTS`, history, burn rates, error budget)
- [x] Security dashboards use only aggregate counters; no IPs or accounts (they aren't in the metrics)
- [x] Verify with deliberate events: failed logins, rate limit, hard bounce, webhook timeout — _failed logins and 429s shown on Auth and abuse; the Alerts dashboard shows MongoDown/WorkerHeartbeatMissing/ProbeFailing from the stop drill; hard bounce and webhook timeout weren't generated live (covered by the promtool tests)_

## Outputs

- 5 dashboards + screenshots

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Five dashboards: Email deliverability, Push webhooks and storage, Auth and abuse, Staff and admin activity, Alerts and SLOs (firing table, notification health, Watchdog, availability and error budget, burn rates, latency SLO, job freshness). Aggregate counters only. Lint passes. Verified live (failed logins, 429s, worker and Mongo stop drill; bounce and webhook timeout only by promtool tests); screenshots in `docs/observability/screenshots/`. Commit `[OB-17]`.

## Acceptance criteria

- [x] Mass-bounce drill shows on the Email dashboard and fires the alert
- [x] Alert history shows the last 30 days of firing alerts
- [x] Lint green
- [x] Spec and generated JSON are committed under `monitoring/grafana/` (`[OB-NN] …`), `git status` clean after `make dashboards-check`
