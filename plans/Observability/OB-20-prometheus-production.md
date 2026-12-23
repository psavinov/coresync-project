# OB-20 · Prometheus production deployment, retention and scrape security

| Field | Value |
|-------|-------|
| **ID** | OB-20 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 1 d |
| **Depends on** | OB-05, OB-09, OB-12 |
| **Related tasks** | SR-19, SF-027, SF-029, BR-10, docs/deployment-options.md C14 |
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

- Done. Nothing left; the live token check against a production-mode API is for the first host (see the doc).

## Objective

A production Prometheus that scrapes every target safely, keeps 30 days within a disk cap, and alerts when it's unhealthy.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Scrape config for production: `authorization.credentials_file` with `METRICS_TOKEN` for api/events/exporter; scrape interval 15 s (business exporter 60 s, blackbox 30 s); `scrape_timeout`, `sample_limit`, `label_limit`, `metric_relabel_configs` keep-lists for cAdvisor/node
- [x] Scrape Alertmanager and the exporters' own `/metrics` (today `prometheus.yml` scrapes only api, events, worker and itself, so `AlertmanagerDown` and notification failures can't be seen); Grafana's `/metrics` internal-only or disabled
- [x] Retention: `--storage.tsdb.retention.time=30d` and `--storage.tsdb.retention.size=8GB`; measured disk per day recorded; volume on a disk with ≥ 3× headroom; alert `PrometheusDiskLow`
- [x] Targets discovery for scaled services: `dns_sd_configs` for api/events/worker replicas on the internal network; no public ports (Prometheus UI reachable only via VPN/SSH or through Grafana)
- [x] Alertmanager production config: real SMTP relay with `smtp_auth_password_file`, owner mailbox, optional Telegram receiver, inhibition rules (target down inhibits dependent alerts), grouping tuned, `send_resolved: true`; a watchdog alert (`Watchdog` always firing) with an external dead-man check documented (owner's choice of service)
- [x] `--web.enable-lifecycle` off, `--web.enable-admin-api` off, `--storage.tsdb.wal-compression`; resource limits; container hardening as SF-029
- [x] Recording rules file (`rules.yml`) for dashboard-heavy ratios, evaluated every 30 s
- [x] Document capacity: series count vs RAM (≈ 18 k series ≈ 300–500 MB), tier-2 scaling, when to move to remote storage (not now)
- [x] Verify: restart Prometheus (WAL replay time), disk full simulation on a small volume, scrape with wrong token → target down alert

## Outputs

- Production `prometheus.yml`, `alertmanager.prod.yml.example`, compose prod service
- Capacity note in `docs/observability/`

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

`monitoring/prometheus.prod.yml` (15 s scrape, 30 s rules, bearer token from the `metrics_token` secret file on api/events/business, DNS discovery of the scaled tiers, same limits and keep-lists as local, enforced by `backend/test/test_prometheus_production.py`), prod compose: 30 d / 8 GB retention, WAL compression, lifecycle and admin API off, no published port. `monitoring/alertmanager.prod.yml.example` (SMTP password file, `send_resolved`, inhibition rules, dead-man receiver) and the same inhibitions locally. `make alert-rules-test` now also runs `promtool check config` on the prod config and `amtool check-config`. Capacity and runbook: `docs/observability/prometheus-production.md`. Verified with throwaway containers: wrong/missing token → `TargetDown`, restart in 2 s, size cap drops the oldest blocks without a crash. Not verified: scrape of a production-mode API with a real token (first host). Recording rules already exist in `rules.yml` (OB-14); evaluation is every 30 s. The 'CI' acceptance is the `make` target and the pytest file (no CI service in the repo).

## Acceptance criteria

- [x] `promtool check config` and `check rules` pass in CI
- [x] Wrong or missing token produces `TargetDown` within 2 min
- [x] Disk-cap behaviour verified: oldest blocks dropped, no crash
