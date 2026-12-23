# Adding a metric

A metric nobody reads isn't added. Checklist:

1. **Declare it** in `backend/src/metrics/definitions.py`: name (`coresync_…`, unit suffix, `_total` for counters), type, help, and for every label the **closed tuple of values** next to the definition (a registry that already exists in code, e.g. `notifications.model.TYPES`, is the source; add a test that keeps both equal). Gauges need `mode` (`livesum`, `max`, …); histograms ≤ 12 buckets.
2. **Count it** with `metrics.count / observe / set_gauge / add_gauge` at the existing choke point. Never pass user input as a label value you didn't list: unknown values become `other`.
3. **Regenerate the doc**: `make metrics-docs`, then add the metric's note to `monitoring/metrics.md` if it needs one.
4. **Name a consumer**: a dashboard panel or an alert rule in `monitoring/` (and a promtool test for a new alert).
5. **Run** `make metrics-check` (cardinality guard, doc sync, label rules). It fails on a label named `user*`, `email`, `ip`, `path`, `token`, `id`, `message`, on a label without a value list, on > 12 buckets, and on a gauge without a mode.
6. **State the series cost** in the PR: name, labels with value counts, expected series; the budget is in the plan's catalog (≈ 18 000 active series at tier 1).

Where processes expose metrics: see `monitoring/metrics.md`. In the worker, never import `prometheus_client` at module level: dramatiq sets the multiprocess directory at boot, and `metrics.bind()` runs lazily on the first call for that reason.
