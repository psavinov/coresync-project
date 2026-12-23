# Grafana provisioning

Grafana reads this folder at start-up, so nothing has to be set up by hand.

| Path | Contents |
|------|----------|
| [`dashboards/`](dashboards/README.md) | Where Grafana finds the dashboards |
| [`datasources/prometheus.yml`](datasources/prometheus.yml) | The connection to Prometheus |

Users and folder permissions can't be set this way in the open-source version: [`monitoring/grafana/bootstrap.py`](../bootstrap.py) does it.
