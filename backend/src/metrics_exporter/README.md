# Business metrics exporter

A separate process that reads totals from MongoDB with a read-only user and offers them to Prometheus: active users,
plan statistics, queue sizes. It runs in the `monitoring` Compose profile.

| File | Contents |
|------|----------|
| [`__main__.py`](__main__.py) | `python -m metrics_exporter` |
| [`collectors.py`](collectors.py) | The queries, at most once a minute |
| [`privacy.py`](privacy.py) | Hides figures based on too few people |
| [`server.py`](server.py), [`settings.py`](settings.py) | The HTTP endpoint and its settings |

Every new figure needs a privacy check first: [business metrics](../../../docs/privacy/business-metrics.md).
