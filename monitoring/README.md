# Monitoring

Prometheus, Alertmanager and Grafana as code. Start it locally with `docker compose --profile monitoring up -d`: Grafana is on
http://localhost:3001, Prometheus on http://localhost:9090.

| File | Contents |
|------|----------|
| [`prometheus.yml`](prometheus.yml), [`prometheus.prod.yml`](prometheus.prod.yml) | What is measured: local, production |
| [`alerts.yml`](alerts.yml), [`rules.yml`](rules.yml) | Alerts, and figures calculated ahead for them |
| [`alerts.test.yml`](alerts.test.yml), [`alerts.long.test.yml`](alerts.long.test.yml) | Tests of the alerts |
| [`alertmanager.yml`](alertmanager.yml), [`alertmanager.prod.yml.example`](alertmanager.prod.yml.example) | Who is told |
| [`blackbox.yml`](blackbox.yml), [`blackbox-targets.yml`](blackbox-targets.yml), [`blackbox-targets.prod.example.yml`](blackbox-targets.prod.example.yml) | Checks from the outside: is it reachable? |
| [`metrics.md`](metrics.md) | Every metric. The table is generated from the code |
| [`grafana/`](grafana/README.md) | Dashboards |

```sh
make alert-rules-test     # check and test the alerts
make dashboards-check     # check the dashboards
make metrics-check        # the metric list matches the code
```

Every alert has a runbook in [`docs/runbooks/`](../docs/runbooks/README.md). How it all fits together: [`docs/observability/`](../docs/observability/README.md).
