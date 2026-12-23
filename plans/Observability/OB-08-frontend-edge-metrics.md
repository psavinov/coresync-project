# OB-08 · Frontend, CSP and edge probes

| Field | Value |
|-------|-------|
| **ID** | OB-08 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 0.75 d |
| **Depends on** | OB-02 |
| **Related tasks** | OB-22, BR-05, SR-09, plan 12 (error tracking) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Code, tests and docs are committed (`[OB-08]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

See browser-side failures, slow pages and an unreachable or expiring edge, from outside the app.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Count server-side: `coresync_frontend_errors_total{source}` where `error_events` are accepted; `coresync_csp_reports_total{directive}` where `csp_reports` are stored (directive from a CSP-directive allowlist, else `other`)
- [x] Web vitals: **not here**, see OB-22 (public ingestion endpoint) — _N/A: OB-22_
- [x] Count rejected/dropped intake too: `coresync_frontend_errors_dropped_total{reason}` (rate_limited, oversize, invalid) so a flood or a broken client is visible, not just silently discarded
- [x] `blackbox_exporter` (digest-pinned) probing: proxy `/health/ready`, SPA index, API ready, TLS certificate expiry for each host name, SMTP and IMAP port reachability of the mail relay; targets from a file — _config and targets file written; probes not run on a live stack_
- [x] Prometheus job with `relabel_configs` mapping `__param_target` to a `target` label from a closed list
- [x] nginx: decide whether proxy metrics are needed (stub_status / `nginx-prometheus-exporter`) or the probes and API metrics suffice; record in an OI item
- [x] Make the SPA release visible: `coresync_app_info` for the web image version (build arg) if cheap — _N/A: the SPA image serves no metrics endpoint; the release is visible through `coresync_app_info` of the API_

## Outputs

- Counters, blackbox config and scrape job
- Series ≤ 300 incl. probes

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-007 | nginx proxy metrics: probes and API metrics are enough for now | Could | ✅ Done |

## Summary

`frontend_errors_total{source}` where `error_events` are accepted, `frontend_errors_dropped_total{reason}` (oversize, invalid, rate_limited), `csp_reports_total{directive}` (directive name only). `blackbox` exporter with modules `http_2xx`, `tcp_connect`, `tls_cert`, targets from `monitoring/blackbox-targets.yml` and a closed `target` label list enforced in the scrape job; production example file included. nginx metrics: not needed at tier 1 (OI-007).

## Acceptance criteria

- [x] Probe fails when the proxy is stopped and when a cert has < 14 days (test cert) — _live: `probe_success` 0 with the proxy stopped (and 0 for its self-signed cert, so verification works); a 3-day test cert gives `probe_ssl_earliest_cert_expiry` = 3.0 days left (an alert on < 14 days is OB-14)_
- [x] A rejected error report increments the dropped counter, not the accepted one
- [x] No URL path, query or message text reaches a label
