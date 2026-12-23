# Application metrics

Technical and product counters for Prometheus.

```python
import metrics
metrics.count("push_total", outcome="sent")
```

| File | Contents |
|------|----------|
| [`definitions.py`](definitions.py) | Every metric, declared once, with the allowed values of each label |
| [`__init__.py`](__init__.py) | `count`, `observe`, `set_gauge` |

A label value that isn't on the list is counted as `other`, so no user data can get into a metric. After adding one, run
`make metrics-docs` and `make metrics-check`. Guide: [adding a metric](../../../docs/observability/adding-a-metric.md). Generated list:
[`monitoring/metrics.md`](../../../monitoring/metrics.md).
