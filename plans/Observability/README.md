# Observability: metrics, dashboards and Grafana for admins: plan

**Status:** implemented; the owner's walk-through and sign-off (OB-21) are left · **Tracker:** [`Observability.md`](Observability.md) (generated) · **Catalog:** [`Metrics-Catalog.md`](Metrics-Catalog.md) · **Dashboards:** [`Dashboards.md`](Dashboards.md)

## Why

Plan 12 (I-12.13) and SF-033 gave us Prometheus, Alertmanager, RED metrics, SSE metrics, a security-event counter and one Grafana dashboard. That answers "is the API up and fast?". It doesn't answer the questions an admin has during a beta: *Are jobs backing up? Is mail being delivered? Is Mongo/Redis healthy? Is the AI coach falling back or costing too much? Did sign-ups and check-ins drop? Is the north star moving?* Business KPIs exist (`metrics_daily`, `/admin/kpis`) but only in Mongo; Grafana can't show them and there is no production Grafana at all (the only one is the local `monitoring` profile with anonymous access and a default admin password). See [`Metrics-Catalog.md` §1](Metrics-Catalog.md) for the full inventory and the eleven gaps.

## Goals

1. Every operational question above has a metric, a panel and, where it should wake someone, an alert.
2. Business KPIs are visible next to the technical ones, **in separate dashboards and folders**, without ever exposing individual users.
3. Cardinality stays bounded by design: a budget (≈ 18 k series at tier 1), closed label sets, and automated guards.
4. Admins reach a hardened Grafana in production (no anonymous access, SSO, per-folder access), dashboards are code in git.
5. Everything is documented well enough that adding a metric or dashboard later is routine.

## Non-goals (tracked as items, not tasks)

Log aggregation (Loki), distributed tracing (OpenTelemetry), external uptime monitoring (Uptime Kuma at another provider, owned by the deployment plan), RUM beyond web vitals, per-customer analytics (Metabase stays the ad-hoc tool). See `Items/OI-*.md`.

## Principles

- **Catalog first.** No metric is added that isn't in the Metrics-Catalog with labels, value lists, expected series and a consumer (panel or alert). `make metrics-check` enforces it.
- **Closed labels.** Enum-backed label values; unknown → `other`. Never user id, e-mail, IP, token, path, free text.
- **Aggregates only for business data.** Business numbers come from `metrics_daily` and domain counters; small buckets (< 5) are suppressed; no per-user labels; privacy review (OB-10) before any business metric ships.
- **Heavy queries stay out of the request path.** Business gauges come from a separate exporter with a read-only Mongo user and a cache; API workers only increment counters.
- **One source of truth for alerts:** Prometheus rules + Alertmanager (promtool-tested), not Grafana-managed alerts. Dashboards show alert state.
- **Dashboards are code** (generator + lint), provisioned read-only. One question per dashboard.
- **Pinned and hardened images.** Every new container follows SF-026…SF-029: digest-pinned, read-only rootfs, dropped capabilities, resource limits, log rotation, internal network, Dependabot entry.
- **Plan first, code later.** This folder is the plan; implementation starts only on the owner's go.

## Phases (22 tasks)

| Phase | Tasks | Outcome |
|-------|-------|---------|
| **P0 · Foundation** | OB-01 inventory and cardinality baseline · OB-02 metrics framework and guardrails | Measured starting point; a place and a test for every new metric |
| **P1 · Technical metrics** | OB-03 API and auth · OB-04 jobs and scheduler · OB-05 Mongo and Redis · OB-06 delivery channels · OB-07 AI coach · OB-08 frontend and edge · OB-09 host, containers, backups · OB-22 web vitals beacon (Should) | The gaps 1–4, 6–8 and 10 closed |
| **P2 · Business metrics** | OB-10 design and privacy review · OB-11 domain counters · OB-12 business exporter · OB-13 revenue (defined; to be wired before billing is switched on) | KPIs and stocks in Prometheus |
| **P3 · Alerts** | OB-14 alert rules and SLOs | New failure modes page someone |
| **P4 · Dashboards and Grafana** | OB-15 dashboard system · OB-16 platform dashboards · OB-17 delivery, security and alert dashboards · OB-18 product dashboards · OB-19 Grafana deployment · OB-20 Prometheus production deployment | 23 dashboards in 6 folders on a hardened production stack |
| **P5 · Close** | OB-21 docs, runbooks, acceptance | Handover, final series measurement |

Order: OB-01 → OB-02 → (OB-03…OB-09 in any order) · OB-10 → OB-11 → OB-12 · OB-22 after OB-10 (consent decision) · OB-15 can start after OB-02 and runs alongside the instrumentation · OB-16/17/18 follow the metrics they show · OB-19/20 can start early (deployment doesn't depend on content) and must finish before OB-21. Estimate ≈ **24 days**.

## Relation to other plans

- **Beta-Readiness:** BR-04 (alerts and dashboards in code), BR-13 (cost caps → AI cost counters), BR-20 (success metrics → Beta exit criteria dashboard), BR-12 (backup freshness), BR-14 (operations) reference these tasks instead of repeating them. Close the matching BR checklist lines when the OB task is done.
- **Security:** SR-20 (logging/monitoring/IR) consumes OB-14 alerts; SF-033 rules stay and get extended; the prod Grafana is in scope for SR-19 (infrastructure) and SR-17 (secrets).
- **Plans 12 and 14:** extend §12.6 observability and §14 analytics dashboards; `metrics_daily` stays the single definition of KPIs.
- **Plan 10 (billing):** revenue metrics (OB-13) wait for it.
- **Simplification (CS):** none; but keep new code in [`backend/src/metrics/`](../../backend/src/metrics/README.md) and [`monitoring/`](../../monitoring/README.md) (OB-02) so it doesn't spread.

## Item priorities

| Priority | Meaning |
|----------|---------|
| **Blocker** | Beta can't safely start without it (e.g. Grafana reachable anonymously in production) |
| **Must** | Before wave 1, or explicitly accepted |
| **Should** | Before wider waves |
| **Could** | Nice to have; may be ⚪ Deferred |

## Workflow

1. Pick the next task (respect **Depends on**); set **Status** 🟨; fill **Resume notes** when pausing.
2. Walk the checklist. Gaps or deferrals found on the way → copy `_TEMPLATE-item.md` to `Items/OI-NNN-<slug>.md` and list it in the task's Items table.
3. Implement in small commits `[OB-NN] <summary>` (CLAUDE.md format; no body, no trailers). Changing a metric also changes the Metrics-Catalog in the same commit.
4. Tick the task's progress steps and run `python3 plans/Observability/sync-observability.py` to rebuild [`Observability.md`](Observability.md).
5. Dashboards, alert rules and Grafana config are committed in [`monitoring/`](../../monitoring/README.md) (tracked), never kept only in a Grafana volume or in [`plans/`](../README.md).
6. A task is ✅ only after step 4 (verified on the `monitoring` stack: series counted, queries return data, promtool and dashboard lint green).

## Deployment design (summary; details in OB-19 and OB-20)

```
 api / events / worker / scheduler ─┐
 business exporter (Mongo read-only) ┤
 mongodb_exporter · redis_exporter ──┼──► Prometheus ──► Alertmanager ──► mail (+ Telegram optional)
 node_exporter · cAdvisor · blackbox ┘        │
                                              └──► Grafana ◄── admins (SSO, TLS, per-folder teams)
```

- **Where:** the `monitoring` profile stays the single switch, now also in `docker-compose.prod.yml` (hardened override) on the ops machine; scraping over the private network; `/metrics` of app services never public. Production scrape of app targets uses `authorization.credentials_file` with `METRICS_TOKEN`.
- **Access:** Grafana on its own host name behind the existing proxy with TLS (or reachable only over VPN/SSH tunnel at tier 1 if the owner prefers; decided in OB-19). Anonymous access off, sign-up off, login form off after SSO works, admin password from a secret file, OAuth (Google, allowed e-mail list or domain) with role mapping, secure cookies, no gravatar/telemetry/plugin installs/external snapshots.
- **Authorization:** Grafana teams *Ops*, *Security*, *Product*, folder permissions set by an idempotent bootstrap script (API) because file provisioning of permissions is Enterprise-only; the owner is the only Admin; nobody edits dashboards in the UI.
- **Data:** Prometheus 30 days / 8 GB cap, 15 s scrape (business exporter 60 s). Long-term business history stays in `metrics_daily`.
- **Backups:** Grafana's SQLite (users, preferences) in the existing backup job; dashboards and datasources are in git.
- **Not used:** Grafana Cloud or any SaaS (consent policy of plan 12), Grafana-managed alerting, anonymous embedding.

## Layout

```
Observability/
  README.md                 this plan
  Observability.md          generated tracker (don't edit)
  Metrics-Catalog.md        inventory, new metrics, cardinality budget
  Dashboards.md             folders, rules, panels per dashboard
  sync-observability.py     rebuilds the tracker
  _TEMPLATE-task.md  _TEMPLATE-item.md
  OB-NN-<slug>.md           22 tasks
  Items/OI-NNN-<slug>.md    gaps, deferrals, decisions
```

Repo files created during implementation (not now): [`backend/src/metrics/`](../../backend/src/metrics/README.md) (definitions, enums, helpers), [`backend/src/metrics_exporter/`](../../backend/src/metrics_exporter/README.md), [`monitoring/`](../../monitoring/README.md) (prometheus, alerts, blackbox, rules, grafana provisioning, generator), [`docs/observability/`](../../docs/observability/README.md), [`docs/runbooks/`](../../docs/runbooks/README.md) additions, Makefile targets `metrics-check`, `alert-rules-test`, `dashboards-check`.
