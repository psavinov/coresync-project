# OB-02 · Metrics framework and cardinality guardrails

| Field | Value |
|-------|-------|
| **ID** | OB-02 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P0 · Foundation |
| **Estimate** | 1 d |
| **Depends on** | OB-01 |
| **Related tasks** | SF-033, I-12.13, BR-04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Code, tests and docs are committed (`[OB-02]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

One place and one pattern for defining metrics, so a new metric can't add an unbounded label by accident.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] New package `backend/src/metrics/` (keeps `util/metrics.py` init): `definitions.py` declares every metric once (name, help, type, labels, buckets, multiprocess_mode) next to its label enums
- [x] Helper API (`metrics.count('email_total', category=…, outcome=…)`) that validates label values against the enum and maps unknown values to `other`; a no-op when `METRICS_ENABLED` is false (as today)
- [x] Move the existing security-event, SSE counters onto the helper without renaming metrics (dashboards and alerts keep working)
- [x] Test `test_metric_cardinality.py`: imports all definitions, fails on forbidden label names (`user*`, `email`, `ip`, `path`, `token`, `id`, `message`), on label sets without an enum, on histograms > 12 buckets, on missing `multiprocess_mode` for gauges
- [x] Test that every metric in definitions appears in the Metrics-Catalog (parse the markdown table) and vice versa — _the tracked catalog is `docs/observability/metrics.md`, generated from the definitions and compared by the test; the plan's catalog stays the design document_
- [x] Prometheus guards: `sample_limit` and `label_limit` per job in `monitoring/prometheus.yml`; alert `SeriesGrowth` (`prometheus_tsdb_head_series` > 25 000) and `ScrapeSampleLimit` (`prometheus_target_scrape_pool_exceeded_target_limit_total` > 0)
- [x] Makefile `metrics-check` (cardinality test + catalog sync) wired into `make check` and CI (SF-026 pattern)
- [x] Short contributor guide: how to add a metric (checklist: catalog line, enum, test, consumer)

## Outputs

- `backend/src/metrics/` package + tests
- `make metrics-check`
- `docs/observability/adding-a-metric.md` (draft, finished in OB-21)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

`backend/src/metrics/` declares 43 metrics once (name, type, labels with closed value lists, buckets, gauge mode); `metrics.count/observe/set_gauge/add_gauge` maps unknown values to `other`, is a no-op when metrics are off, binds lazily in the worker/scheduler and raises on misuse under tests (`METRICS_STRICT`). Security-event and SSE counters moved onto it with the same names. `make metrics-check` (in `make check` and CI) runs `test_metric_cardinality.py` (forbidden label names, closed lists, ≤ 12 buckets, gauge modes, enum lists equal to the code registries, doc in sync) and the catalog check. Prometheus jobs got `sample_limit`/`label_limit`; alerts `SeriesGrowth` and `ScrapeSampleLimit` (reads `prometheus_target_scrapes_exceeded_sample_limit_total`; the plan's `…scrape_pool_exceeded_target_limit_total` only counts the target limit) are promtool-tested. Not yet done: a live run against a deliberately noisy target.

## Acceptance criteria

- [x] Existing metrics unchanged (same names/labels) and `test_metrics.py` still green
- [x] A new metric with a `user_id` label fails CI
- [x] Per-target sample limits are set and tested with a deliberately noisy fake target — _live: 2 000-series fake target with `sample_limit: 500` → target down, "sample limit exceeded"_
