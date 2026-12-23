# Observability: what runs where (OB-21)

Metrics, alerts and dashboards for the admins of CoreSync. Everything is code in git; nothing lives only in a UI.

| Piece | Local (`--profile monitoring`) | Production (`docker-compose.prod.yml`) | Doc |
|-------|-------------------------------|----------------------------------------|-----|
| Application metrics (`/metrics` on api, events, worker :9191, scheduler :9194, business exporter :9192) | open in dev mode | bearer `METRICS_TOKEN`, internal network only | [metrics.md](../../monitoring/metrics.md), [adding-a-metric.md](adding-a-metric.md) |
| Exporters: mongodb, redis, blackbox, node, cAdvisor | no published port | same, hardened | [metrics.md](../../monitoring/metrics.md) |
| Prometheus | http://localhost:9090, 10 s scrape, 7 days | no published port, 15 s, 30 days / 8 GB | [prometheus-production.md](prometheus-production.md) |
| Alertmanager | http://localhost:9093, mails to Mailpit (http://localhost:8025) | real relay, mailbox, dead-man receiver | [prometheus-production.md](prometheus-production.md), [alerts.md](alerts.md) |
| Grafana | http://localhost:3001, `admin` / `admin`, anonymous viewer | `https://<GRAFANA_HOST>`, Google SSO, teams and folders, nothing anonymous | [grafana.md](grafana.md) (access, SSO, teams, break-glass), [dashboards.md](dashboards.md) |
| Runbooks | | | [../runbooks/README.md](../runbooks/README.md) |

Ports local: Prometheus 9090 (`PROMETHEUS_PORT`), Alertmanager 9093 (`ALERTMANAGER_PORT`), Grafana 3001 (`GRAFANA_PORT`). In
production none is published: Grafana is reached through the proxy host, Prometheus and Alertmanager through a tunnel.

## The rules that keep it small

- **Catalog first.** A metric exists only with labels, closed value lists, expected series and a consumer (panel or alert);
  `make metrics-check` enforces it. Business numbers are aggregates, small buckets (< 5) are suppressed, no per-user labels.
- **Budget:** ≈ 18 000 active series at tier 1; measured ≈ 4 000 ([prometheus-production.md](prometheus-production.md)).
- **One source of truth for alerts:** Prometheus rules + Alertmanager, tested with promtool (`make alert-rules-test`).
  Dashboards show alert state; they never define alerts.
- **Dashboards are code:** spec → JSON (`make dashboards`), linted (`make dashboards-check`), provisioned read-only.

## Everyday commands

```sh
docker compose --profile monitoring up -d            # the local stack
make metrics-check dashboards-check alert-rules-test  # what CI-style checks run
```

Handover state and the open items of the plan are in [`plans/Observability/`](../../plans/Observability/README.md) (not in git).
