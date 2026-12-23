# OB-10 · Business metrics: definitions and privacy review

| Field | Value |
|-------|-------|
| **ID** | OB-10 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P2 · Business metrics |
| **Estimate** | 0.5 d |
| **Depends on** | OB-01 |
| **Related tasks** | SR-21, SR-22, SR-23, BR-17, BR-20, plan 14, docs/privacy/ |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant) — _N/A: design only; the suppression test is specified for OB-12_
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _N/A: no metric is emitted by this task_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Design note `docs/privacy/business-metrics.md` committed (`[OB-10]`), Catalog §2.2 updated, OI-006 proposed, OI-010 filed.: the owner approved everything with the recommended options and thresholds. OB-11 and OB-12 may start.

## Objective

Decide exactly which business numbers go to Prometheus/Grafana, from which source, with which privacy safeguards, before any code is written.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] One definition per KPI, taken from `analytics/metrics.py` (north star, DAU/WAU/MAU, stickiness = DAU/MAU, activation, retention, funnel, NPS/CSAT, AI rates); no second definition in Grafana — _§2: 21 KPIs mapped to `metrics_daily` fields; stickiness and pooled cohort rates become helpers in `analytics/metrics.py`, not Grafana formulas_
- [x] Decide counters vs gauges: live domain counters (OB-11) for flows, exporter gauges (OB-12) for stocks and daily KPIs; list each business metric's source and refresh cadence — _§3: source, cadence, basis and consumer for every family_
- [x] Consent: `metrics_daily` counts consenting users only; domain counters count operational events of all users. Decide and document whether operational counters (e.g. sign-ups, check-ins) are legitimate-interest aggregate statistics, and that they never feed per-user profiles; record in RoPA (`docs/privacy/`) — _§7: legitimate interest proposed (OI-006); web vitals (OB-22) only with consent; RoPA entry drafted; notice wording in OI-010_
- [x] Special-category data: no metric derives from value, goal or action *content* (titles, categories that reveal health, religion, sexuality, family). Allowed: counts, rates and **structural completeness** (is a target set, does a goal have actions, how many per user); category/value-type breakdowns are **excluded** — _§4: category, template and suggestion-template breakdowns excluded_
- [x] Approve the plan-structure metric set (Catalog §2.2-B2: entity counts, target fill min/mid/max, goal issues, plan stages, per-user stats, alignment, value status) and confirm each is content-free; confirm percentile/avg metrics may be exposed given k-anonymity ≥ 5 — _§4: all 11 B2 metrics checked as content-free; two catalog errors fixed (8 insight codes incl. WINS; repeat values are none + REPEAT_RULES); percentiles allowed with the floor_
- [x] k-anonymity: any breakdown (language, state) shows buckets < 5 as absent; define the rule and where it is enforced (exporter) — _§5: `K_MIN = 5`, removal not zero, complementary suppression, enforced in `metrics_exporter.privacy.suppress`_
- [x] Who may see business dashboards (Product team only), retention of the series (30 days; KPI history lives in `metrics_daily`), whether Grafana access is logged — _§8: Product team folder (OB-19), Grafana router logging 30 days, Prometheus ≤ 30 d (OB-20); access is logged_
- [x] Beta exit criteria from BR-20: map each to a metric and threshold (feeds the 'Beta exit criteria' dashboard) — _§9: thresholds approved and copied into BR-20_
- [x] Confirm what is **not** exported (list in the Catalog): per-user data, free text, e-mail, IP, device ids, coordinates (places), social graph edges — _§6_

## Outputs

- Short design note in `docs/privacy/` + RoPA line + Catalog §2.2 updated
- Decisions recorded as OI items where open

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-006 | Legal basis for counting operational events regardless of consent: legitimate interest | Must | ✅ Done |
| OI-010 | Privacy notice sentence and RoPA entry for aggregate usage statistics | Must | ⬜ Open |

## Summary

Design in `docs/privacy/business-metrics.md`. KPIs keep one definition in `analytics/metrics.py`. The exporter copies `metrics_daily` (last complete day). Cohort rates are pooled over 7 cohort days, because daily beta cohorts are under 5 people. Flows are live counters (OB-11); stocks and plan structure are exporter gauges (OB-12; plan structure is computed hourly). All B2 plan-structure metrics are content-free. Breakdowns by value or goal category, template or suggestion template are excluded (Art. 9 risk). k ≥ 5 is enforced in the exporter: removal, not zero, plus complementary suppression. Operational totals use legitimate interest (OI-006); the notice and RoPA are OI-010. Business dashboards are for the Product team only, with access logged; Prometheus keeps series at most 30 days. BR-20 exit criteria are mapped to metrics with proposed thresholds. Approved by the owner.

## Acceptance criteria

- [x] Every business metric has: definition, source, cadence, privacy basis, consumer
- [x] Owner has approved the list before OB-11/OB-12 start — _, all recommended options_
- [x] No metric exposes data derived from value/goal/action content
