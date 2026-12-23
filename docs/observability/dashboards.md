# Dashboards: folders, how to add or change one (OB-21)

21 dashboards in 6 folders (plus the Revenue placeholder, hidden until billing exists), generated from specs in `monitoring/grafana/spec/` into `monitoring/grafana/dashboards/`
(committed). Grafana reads them read-only; nothing can be saved from the UI. Design rules: one question per dashboard, at
most 12 panels, thresholds equal the alert thresholds, aggregates only for business data.

| Folder | Audience (production) | Dashboard | Runbook |
|--------|----------------------|-----------|---------|
| 00-start-here | everyone | Admin home (`cs-start-admin-home`) | — |
| 10-platform | Ops | API endpoints (`cs-platform-api-endpoints`) | ../runbooks/api-health.md |
| 10-platform | Ops | Background jobs (`cs-platform-background-jobs`) | ../runbooks/job-backlog.md |
| 10-platform | Ops | Containers and host (`cs-platform-containers-and-host`) | ../runbooks/edge-host.md |
| 10-platform | Ops | Data stores (`cs-platform-data-stores`) | ../runbooks/mongo.md |
| 10-platform | Ops | Edge and uptime (`cs-platform-edge-and-uptime`) | ../runbooks/edge-host.md |
| 10-platform | Ops | Frontend health (`cs-platform-frontend-health`) | ../runbooks/api-health.md |
| 10-platform | Ops | Live notifications (SSE) (`cs-platform-live-notifications`) | ../runbooks/api-health.md |
| 10-platform | Ops | Service health (`cs-platform-service-health`) | ../runbooks/api-health.md |
| 20-delivery | Ops | Email deliverability (`cs-delivery-email-deliverability`) | ../runbooks/mass-bounce.md |
| 20-delivery | Ops | Push, webhooks and storage (`cs-delivery-push-webhooks-storage`) | ../runbooks/job-backlog.md |
| 30-security | Security | Auth and abuse (`cs-security-auth-and-abuse`) | ../runbooks/security-incident.md |
| 30-security | Security | Staff and admin activity (`cs-security-staff-and-admin-activity`) | ../runbooks/security-incident.md |
| 40-product | Product (viewer) | AI coach (`cs-product-ai-coach`) | ../runbooks/ai-cost.md |
| 40-product | Product (viewer) | Beta exit criteria (`cs-product-beta-exit-criteria`) | — |
| 40-product | Product (viewer) | Engagement and retention (`cs-product-engagement-and-retention`) | — |
| 40-product | Product (viewer) | Growth and activation (`cs-product-growth-and-activation`) | — |
| 40-product | Product (viewer) | Plan quality (`cs-product-plan-quality`) | — |
| 40-product | Product (viewer) | Social and community (`cs-product-social-and-community`) | — |
| 40-product | Product (viewer) | Support and compliance (`cs-product-support-and-compliance`) | ../runbooks/support-tickets.md |
| 90-alerts | Ops, Security | Alerts and SLOs (`cs-alerts-alerts-and-slos`) | ../observability/alerts.md |

Screenshots of every dashboard on the local stack (synthetic data): [screenshots/](screenshots/).

## Change a dashboard

1. Edit the spec (`monitoring/grafana/spec/*.py`): panels as `(type, title, expr, unit, thresholds)`. Take thresholds from the
   shared `STEPS` so the tile and the alert agree.
2. `make dashboards` regenerates the JSON; `make dashboards-check` lints it (panel count, units, queries parse with promtool,
   every metric is in the catalog, stale JSON). Commit spec and JSON together.
3. Reload: local Grafana picks the file up within 30 s; production after `docker compose up -d grafana` (read-only mount).
4. Look at it on real data: `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh` or click through the
   SPA, open the dashboard with a 30 minute range. A tile that reads "No data" for a metric that can legitimately be absent
   needs `or vector(0)` or an explanatory text.

## Add a dashboard

Add a function to the matching spec module, register it in `build_dashboards.py`, give it a runbook line in its
description, link it from **Admin home**, then steps 2–4. A new folder also needs a team in `monitoring/grafana/bootstrap.py`
(see [grafana.md](grafana.md)).

## Add a panel for a new metric

[adding-a-metric.md](adding-a-metric.md) first (the metric needs a catalog entry), then the steps above. Business metrics
(product folder) need the privacy review of `docs/privacy/business-metrics.md`.
