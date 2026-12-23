# Series baseline (OB-01) and how to measure

Measured on the code before the OB-02/03 changes ("before") and after OB-03 ("after"). Reproduce:

```
cd backend/src && ../.venv/bin/python -m scripts.measure_series        # in-process, no Docker: one request per route
```

On a running `--profile monitoring` stack (after clicking through the SPA / `scripts/load/run_k6.sh`), in Prometheus:

```
count({__name__=~".+"})                                                    # all active series
topk(20, count by (__name__) ({__name__=~".+"}))                           # per metric name
count by (job) ({__name__=~".+"})                                          # per job
count(count by (url_rule, method) (coresync_http_request_duration_seconds_count{service="api"}))   # routes seen
prometheus_tsdb_head_series                                                # alert SeriesGrowth reads this
```

## HTTP histogram: before and after

| | Before | After (OB-03) |
|---|---:|---:|
| URL rules in the API app (`url_map`) | 367 | 367 (unchanged) |
| Distinct `url_rule` × `method` series | 349 (every route twice: legacy path and `/api/v1`) | 205 (one canonical route, prefix stripped) |
| Histogram buckets | 15 (client defaults) | 11 (10 + `+Inf`) |
| Series per (route, method, status) | 18 | 14 (13 in gunicorn multiprocess: no `_created`) |
| One status per route (the sweep) | **6 282** | **2 870** |
| Realistic: 3 status values / 3 status classes | ≈ 18 800 | ≈ 8 600 (≈ 8 000 multiprocess) |
| Budget (catalog §3) | ≤ 8 000 | at the limit with three classes; two classes (2xx, 4xx) ≈ 5 700 |

The exact `status` moved to the counter `coresync_http_request_total{service,method,status}` (13 series), which the alerts read.

## Surprises (what the plan assumed vs the code)

1. **Routes:** 367 URL rules and 349 labelled route/method pairs, not ≈ 229. The `/api/v1` aliases (I-15.01) doubled every `url_rule`. Fixed in OB-03 by labelling with the route without the prefix.
2. **`/events/stream` exclusion** matched the unversioned path only; `/api/v1/events/stream` was recorded (a request that lasts minutes in the latency histogram). Now excluded on the canonical path.
3. **Rate limiters:** 67 named limiters (`rate_limit(…, "scope")`, `FailureThrottle`), not ≈ 15. One `limiter` label with 67 values is still tiny (67 series).
4. **Prometheus scraped one worker** (`worker:9191` static) and never Alertmanager or the scheduler. Now `dns_sd` for the worker, plus scheduler, Alertmanager, Mongo, Redis, node, cAdvisor and probe jobs.
5. **Every scrape job had no sample or label limit.** Added (`monitoring/prometheus.yml`) with alert `ScrapeSampleLimit`; the plan named `prometheus_target_scrape_pool_exceeded_target_limit_total`, which only counts the *target* limit, so the alert also reads `prometheus_target_scrapes_exceeded_sample_limit_total`.
6. **Queues:** 4 (`default`, `email`, `analytics`, `webhooks`), **25** periodic jobs; no `ai` queue.
7. **Multiprocess:** no `pid` label leaks (`coresync_app_info` uses `multiprocess_mode="max"`, the SSE gauge only exists on `events`, which runs a single process); dead gunicorn workers are cleaned in `child_exit`. New gauges declare their mode.

## Consumer map (existing metrics)

| Metric | Used by |
|---|---|
| `coresync_http_request_duration_seconds` | overview dashboard (p50/p95/p99, errors, per route) |
| `coresync_http_request_total` | alerts `ServerErrors`, `UnauthorizedSurge`; dashboard (errors by status) |
| `coresync_security_events_total` | 6 security alerts |
| `dramatiq_*` | dashboard (throughput, errors, retries, in progress, duration), alert `JobFailures` |
| `coresync_sse_*` | dashboard (no alert) |
| `up` | `TargetDown` |
| **Unused** | `coresync_app_info`, `coresync_exporter_info` (OB-15 release annotation will use `coresync_app_info`) |
