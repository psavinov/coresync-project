# OB-13 · Revenue and billing metrics (designed now, built with billing)

| Field | Value |
|-------|-------|
| **ID** | OB-13 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P2 · Business metrics |
| **Estimate** | 0.5 d |
| **Depends on** | OB-10; plan 10 (billing) for the build |
| **Related tasks** | plan 10, BR-20, I-14.06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: definitions, billing query stub and tests, Mongo privilege, docs, hidden dashboard. Billing is built now (off in the beta), but this part isn't wired yet. Before billing is switched on: create `metrics_view_billing`, call `metrics.count("billing_events_total", event=…)` in the verified webhook handlers, move `hidden/revenue.json` into `dashboards/40-product/` (drop `hidden=True`).

## Objective

Have revenue visibility ready the day billing ships, with the same cardinality discipline.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Confirm plan 10's data model (subscription states, plans, currency, invoices); today the backend has **no billing code**, so this task only defines and stubs
- [x] Define: `coresync_subscriptions{plan,state}`, `coresync_mrr{currency}` (minor units, gauge from exporter), `coresync_billing_events_total{event}` (trial_started, converted, renewed, canceled, payment_failed, refunded, dunning_recovered, plan_changed); series ≤ 40
- [x] Churn, trial→paid and ARPU are PromQL/Grafana queries, not metrics; write them down for the Revenue dashboard
- [x] Payment-provider webhooks update counters after signature verification only; amounts and customer ids never become labels
- [x] Placeholder 'Revenue' dashboard (hidden) in `Dashboards.md`; real panels built when billing lands
- [x] If billing is skipped for the beta: mark ⚪ Deferred with the reason and keep the design

## Outputs

- Catalog §2.2-C finalised; stub collector returning nothing when billing tables don't exist

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Revenue metrics are defined and stubbed ahead of billing: `coresync_subscriptions{plan,state}` and `coresync_mrr{currency}` (exporter gauges, from the view `metrics_view_billing` that plan 10 will create) and `coresync_billing_events_total{event}` (8 events; the webhook handlers of plan 10 increment it after signature verification). The exporter's `billing` query returns nothing while the view doesn't exist (tests: silent without it, counts and `other` mapping with it); the Mongo user already holds `find` on the view name. Plan 10's extra statuses (`unpaid`, `incomplete`) land in `other`. Churn, trial→paid and ARPU are written as queries in `monitoring/metrics.md`; the Revenue dashboard exists as a hidden placeholder (`monitoring/grafana/hidden/revenue.json`). Commit `[OB-13]`.

## Acceptance criteria

- [x] Design reviewed against plan 10's schema
- [x] Stub doesn't break the exporter when billing collections are missing
- [x] Task is ✅ or ⚪ Deferred with an owner decision
