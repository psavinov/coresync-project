# Dashboard sources

The dashboards written in Python, one file per Grafana folder.

| File | Dashboards |
|------|------------|
| [`home.py`](home.py) | Start page |
| [`platform.py`](platform.py) | API, jobs, databases, host, live notifications |
| [`delivery.py`](delivery.py) | Email, push, webhooks, storage |
| [`security.py`](security.py) | Sign-in, abuse, staff activity |
| [`product.py`](product.py) | Growth, engagement, plan quality, AI, Community, revenue |
| [`alerts.py`](alerts.py) | Alerts and service goals |

After an edit, run `make dashboards` and `make dashboards-check`. The building blocks and shared thresholds are in
[`monitoring/grafana/build_dashboards.py`](../build_dashboards.py); the rules (at most 12 panels, units, wording) are in
[dashboard rules](../../../plans/Observability/Dashboards.md).
