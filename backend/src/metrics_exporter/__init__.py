"""Business exporter (OB-12): stocks, daily KPIs and plan statistics from MongoDB as Prometheus gauges.

    python -m metrics_exporter          # from backend/src; compose service `metrics-exporter`, profile monitoring

A separate process on its own read-only MongoDB user (`coresync_metrics`, mongo/initdb/30-metrics-user.js), so the
API workers never run these queries and an exporter outage can't touch the API. It reads only aggregates
(`metrics_daily`, the hourly `plan_stats` document) and field-limited views (collectors.py). Results are cached for
60 s; every value passes the k-anonymity floor first (privacy.py, docs/privacy/business-metrics.md §5).
Metrics: `metrics/definitions.py` (scope "exporter"), docs/observability/metrics.md.
"""
