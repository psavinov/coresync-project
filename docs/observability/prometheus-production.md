# Prometheus and Alertmanager in production (OB-20)

Used with `docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring up -d`. The local stack
(`monitoring/prometheus.yml`, 10 s scrape, 7 d retention, published port 9090) stays as it is.

## What runs

| Piece | Production setting | File |
|-------|--------------------|------|
| Scrape config | 15 s (business exporter 60 s, blackbox 30 s), rules every 30 s, same jobs / `sample_limit` / `label_limit` / keep-lists as local (a test keeps them equal) | `monitoring/prometheus.prod.yml` |
| Scrape auth | `api`, `events`, `business` send `Authorization: Bearer <METRICS_TOKEN>` from the `metrics_token` secret file; the other targets are internal and unauthenticated | compose `secrets:` |
| Discovery | `api`, `events`, `worker` by DNS (`dns_sd_configs`, every replica of a scaled service) | `prometheus.prod.yml` |
| Retention | 30 days **or** 8 GB, whichever first; WAL compression on | `command:` in `docker-compose.prod.yml` |
| Exposure | no published port; the UI is reachable through an SSH tunnel to the container or the VPN, never the internet. `--web.enable-lifecycle` and `--web.enable-admin-api` are off (reload = `docker compose restart prometheus`) | compose |
| Hardening | read-only rootfs, no capabilities, `no-new-privileges`, 1 GB / 1 CPU / 128 pids, log rotation, health check (OB-19) | compose |
| Grafana `/metrics` | not scraped; it stays internal (`grafana.prod.ini`) | |
| Alertmanager | `monitoring/alertmanager.prod.yml` (copy of `alertmanager.prod.yml.example`, git-ignored), SMTP password from the `alertmanager_smtp_password` secret file, `send_resolved: true`, inhibition rules (Mongo/Redis/API down hide the alerts they cause), `Watchdog` routed to the dead-man receiver | |

## Set-up

```bash
mkdir -m 700 -p secrets
printf '%s' "$METRICS_TOKEN" > secrets/metrics_token        # the same value the API and the business exporter get
openssl rand -hex 24 > secrets/alertmanager_smtp_password    # replace with the real relay password
chmod 644 secrets/metrics_token secrets/alertmanager_smtp_password
cp monitoring/alertmanager.prod.yml.example monitoring/alertmanager.prod.yml   # fill in the three CHANGE-ME values
cp monitoring/blackbox-targets.prod.example.yml monitoring/blackbox-targets.yml  # real host names
```

The `metrics_token` file must not contain a newline (use `printf`), or every token job fails with 401.

`ALERTMANAGER_CONFIG`, `METRICS_TOKEN_SECRET` and `ALERTMANAGER_SMTP_PASSWORD_SECRET` override the default paths.

**Dead-man check (OI-005).** `Watchdog` fires forever; the `deadman` receiver should call an external uptime service
(e.g. a push monitor at another provider) every minute. When it stops, Prometheus, Alertmanager or the host is down.
Put its URL in `webhook_configs` of the example; it is the owner's choice of service.

## Capacity

| Measure | Value | How |
|---------|-------|-----|
| Head series, local stack, all exporters, after a k6 run | ≈ 4 000 | `prometheus_tsdb_head_series` (budget ≤ 18 000, `SeriesGrowth` warns at 25 000) |
| Samples per second | ≈ 320 at 10 s scrape (≈ 220 at 15 s) | `rate(prometheus_tsdb_head_samples_appended_total[10m])` |
| Prometheus RSS | ≈ 130–140 MB at 4 000 series | `process_resident_memory_bytes` |
| Disk per day (estimate) | ≈ 1.5 B/sample: 4 000 series ≈ 30 MB/day; the full 18 000-series budget at 15 s ≈ 160 MB/day ≈ 4.8 GB per 30 days | the TSDB had not compacted yet, so bytes per sample is the usual 1–2, not measured |

Rules of thumb: ≈ 8 KB RAM per active series plus churn, so **18 k series ≈ 300–500 MB** (the 1 GB limit leaves room for
queries). 8 GB covers 30 days of the full budget with margin; the volume should have at least 3× that free
(`DiskFillingUp` and `PrometheusDiskLow` warn). Tier 2 (several hosts, more than 18 k series) means a larger limit and
`retention.size`, not a second Prometheus; move to remote storage only when one host can't hold 30 days.

## Checks that were run (throwaway containers on the same image)

| Check | Result |
|-------|--------|
| `make alert-rules-test` | `promtool check config` on `prometheus.prod.yml` (71 alert rules, 10 recording rules) and `amtool check-config` on the example pass |
| Wrong or missing token | the target answers 401, `up == 0`, `TargetDown` becomes active at once and fires after its 2 min `for:` |
| Restart | WAL replay 1.5 ms on a small head, ready in 2 s; the 30-day / 8 GB head replays in seconds to a minute at this size (WAL is compressed) |
| Size cap | 6 days of 200-series blocks (2.8 MB) with `retention.size=1MB`: the oldest blocks were deleted down to 1.4 MB, no crash, restart clean |
| Live scrape of the API with a real token | not run: needs a production-mode API (real Mongo and Redis passwords, SF-024). Run it on the first host: `curl -H "Authorization: Bearer $METRICS_TOKEN"` against `api:8000/metrics`, then watch `up{job="api"}` |

## Runbook: a token job is down

1. Prometheus → Status → Targets: `401 Unauthorized` means the secret differs from `METRICS_TOKEN` (trailing newline,
   rotated token). Fix `secrets/metrics_token`, `docker compose restart prometheus`.
2. `connection refused` / timeout: the service itself is down; see `docs/runbooks/api-health.md`.
3. Rotating the token: change `.env` and the secret file together, restart `api`, `events`, `metrics-exporter`, `prometheus`
   (`docs/runbooks/secret-rotation.md`).

## Alert runbook: the monitoring itself

| Alert | What it means | First check | Fix |
|-------|---------------|-------------|-----|
| `AlertmanagerDown` | no alert can be delivered (the dead-man check still pages) | `docker compose ps alertmanager`, `logs --since 15m alertmanager` | fix the config error and restart; a bad `alertmanager.prod.yml` is the usual cause (`make alert-rules-test` checks the example) |
| `AlertmanagerNotificationsFailing` | mails are not leaving: relay down, wrong password, blocked port | Alertmanager `logs`, then the relay's status page | correct `secrets/alertmanager_smtp_password` or the smarthost; send a test with `amtool alert add test` |
| `PrometheusRuleFailures` | a rule expression errors at evaluation | Status → Rules in the UI shows the error | fix `alerts.yml` / `rules.yml`, `make alert-rules-test`, restart |
| `PrometheusNotificationsDropped` | the queue to Alertmanager overflowed | is Alertmanager up and reachable? | restore Alertmanager; reduce alert noise |
| `ScrapeFailing` | a target answers some scrapes and fails others | Status → Targets, `lastError` | timeouts: raise `scrape_timeout` or fix the slow target; 401: the token runbook above |
| `PrometheusDiskLow` | the TSDB is above 90% of 8 GB; the oldest data will be dropped | `du -sh` of the volume, `prometheus_tsdb_head_series` | find the series growth (`SeriesGrowth`, `adding-a-metric.md`), or raise `retention.size` and the volume |

Who to call: the owner (single operator during the beta); there is no second line until a second operator exists.

## Final measurement (OB-21)

Local stack in dev mode (the prod override needs real secrets and a Linux host), `scripts/load/run_k6.sh` flows at 100 req/s for
120 s (12 128 requests, 0% failed, login p95 255 ms, other flows p95 < 13 ms), then all exporters up. Series are the samples of
the last scrape per job after relabeling.

| Group | Series | Budget | |
|-------|-------:|-------:|-|
| API + events HTTP and app metrics | 318 + 55 | ≤ 8 000 | k6 touches 5 flows; the OB-03 sweep of every route is ≤ 2 870 per status class (`baseline.md`) |
| Jobs (worker + scheduler) | 603 + 52 | ≤ 1 500 | |
| Mongo (exporter, keep-list) | 351 | ≤ 700 | |
| Redis | 185 | ≤ 200 | |
| Business exporter | 91 | ≤ 500 | little data in the local database |
| Host + probes (node, blackbox) | 628 + 23 | ≤ 5 000 | cAdvisor is empty on Docker Desktop: add its ≈ 1 500–3 000 on Linux (OI-004) |
| Prometheus + Alertmanager | 1 055 + 457 | ≤ 1 000 → **revised to ≤ 1 600** | the budget counted Prometheus itself only; Alertmanager's own metrics were left out |
| **Head series total** | **≈ 4 000** | ≤ 18 000 | `prometheus_tsdb_head_series`; ≈ 8 000 with cAdvisor and the full route sweep |

| Other | Value |
|-------|-------|
| Prometheus RSS | ≈ 130 MB |
| Samples/s | ≈ 340 at 10 s scrape |
| Disk per day | ≈ 30 MB/day (estimate, see Capacity); local TSDB 8 MB after 70 minutes |
| Dashboard queries | all 247 panel queries run in < 2 s on a 6 h range; 0 errors |
