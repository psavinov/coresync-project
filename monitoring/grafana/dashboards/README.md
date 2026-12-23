# Generated dashboards

**Generated: don't edit.** Grafana reads these JSON files directly; each folder here is a folder in Grafana.

| Folder in Grafana | For | Source |
|-------------------|-----|--------|
| 00 Start here | everyone | [`monitoring/grafana/spec/home.py`](../spec/home.py) |
| 10 Platform | operations | [`monitoring/grafana/spec/platform.py`](../spec/platform.py) |
| 20 Delivery | operations: mail, push, webhooks | [`monitoring/grafana/spec/delivery.py`](../spec/delivery.py) |
| 30 Security | security | [`monitoring/grafana/spec/security.py`](../spec/security.py) |
| 40 Product | product | [`monitoring/grafana/spec/product.py`](../spec/product.py) |
| 90 Alerts | operations | [`monitoring/grafana/spec/alerts.py`](../spec/alerts.py) |

Change the source, run `make dashboards`, and commit both. What each dashboard answers: [dashboards](../../../docs/observability/dashboards.md).
