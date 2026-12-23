# Hidden dashboards

Generated dashboards that Grafana doesn't show yet. They are marked `hidden=True` in [`monitoring/grafana/spec/`](../spec/README.md).

[`revenue.json`](revenue.json) waits for the billing metrics: they are defined, but the billing code doesn't fill them yet. Once it does, remove
`hidden=True` and run `make dashboards`. Task: [OB-13](../../../plans/Observability/OB-13-revenue-billing-metrics.md).
