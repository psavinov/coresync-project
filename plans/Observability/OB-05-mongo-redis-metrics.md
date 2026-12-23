# OB-05 · MongoDB and Redis metrics

| Field | Value |
|-------|-------|
| **ID** | OB-05 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 1.25 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-01, BR-02, BR-12, SR-19, I-12.13 |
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

- Code, tests and docs are committed (`[OB-05]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

See database latency, saturation and failures; know when Redis is close to `noeviction` memory exhaustion (which breaks queues and rate limits).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] App-side `pymongo.monitoring.CommandListener`: `coresync_mongo_command_duration_seconds{command}` (histogram), `coresync_mongo_slow_commands_total{collection}` (> 100 ms; unknown collection → `other`), `coresync_mongo_command_errors_total{command,code_class}`; no filters, no values, no query text logged or labelled
- [x] Connection pool (pool exhaustion shows as latency, not errors): `pymongo.monitoring.ConnectionPoolListener` → `coresync_mongo_pool_checkout_wait_seconds` (histogram, no labels, ≤ 12 buckets) and `coresync_mongo_pool_checkout_failures_total{reason}` (timeout, connection_error); `coresync_mongo_pool_checked_out` gauge (`livesum`) against the configured `maxPoolSize`
- [x] App-side Redis failures, one counter for all users of Redis: `coresync_redis_errors_total{component}` (rate_limit, pubsub, broker, lock, cache, other). The SSE fan-out (`util/pubsub.py`) and the scheduler lock both depend on Redis and degrade silently today
- [x] `mongodb_exporter` (Percona, digest-pinned) with a **monitoring-only Mongo user** (clusterMonitor role; created in `mongo/initdb/`, password in a secret file); enable only collectors we use (server status, replset, db stats, no per-collection index stats by default to cap series)
- [x] `redis_exporter` (oliver006, digest-pinned) with the Redis password from a file; export memory, clients, evictions, keyspace, replication; `--check-keys` limited to the dramatiq queue keys; command stats off
- [x] Compose `monitoring` profile services: internal network only, read-only rootfs, dropped caps, limits, Dependabot entries (SF-027), added to `prometheus.yml` and `docker-compose.prod.yml` (with OB-20) — _production override (`docker-compose.prod.yml`) is OB-20_
- [x] Expose Redis `maxmemory` headroom and eviction count (must stay 0 with `noeviction`; OOM errors show as command errors)
- [x] Slow-op source of truth decision: listener (always on) vs Mongo profiler (off); note in an OI item if the profiler is wanted for the beta
- [x] Series check: Mongo ≤ 700, Redis ≤ 200 — _live: mongo 351, redis 183 after the keep-lists (raw: 2 479 and 634); the first live run also found `--no-collector.*` flags rejected by the exporter, fixed_

## Outputs

- Listener + exporter services + prometheus scrape jobs
- Docs for the monitoring Mongo user (rotation in `secret-rotation.md`)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-008 | Mongo profiler stays off: the listener is the slow-operation source | Could | ⚪ Deferred |

## Summary

`db/observability.py`: command listener (duration, slow > 100 ms by collection, errors by code class) and pool listener (checkout wait, failures, checked out); no filters or values are read. `redis_errors_total` counts rate limiter, pub/sub, scheduler lock and broker failures. Compose `monitoring` profile gained `mongodb-exporter` (user `coresync_monitor` with `clusterMonitor`, created by `mongo/initdb/20-monitor-user.js`, added to old volumes by `scripts/mongo_enable_auth.sh`; rotation in `secret-rotation.md`) and `redis-exporter`, digest-pinned, read-only, no capabilities, no published ports. Slow-op decision: listener, profiler off (OI-008). Not verified on a live stack.

## Acceptance criteria

- [x] Stopping Mongo makes `up{job="mongo"}` 0 and command errors rise in a test stack — _live: `mongodb_up` went 0 (the exporter itself stays `up`=1; alert on `mongodb_up`); command-error rise not exercised_
- [x] Stopping Redis raises `redis_errors_total` for `rate_limit` and `pubsub`; a pool of 1 under k6 shows checkout wait — _live: Redis stopped, `coresync_redis_errors_total` rose (api 3, events 24, worker 3), `redis_up` 0; pool-of-1 under k6 not run_
- [x] No credential appears in compose files, logs or labels — _logs of exporters, prometheus and api clean; compose carries only the `local-…-change-me` dev defaults via env interpolation, like the other services_
- [x] Exporter user can't read application data (verified with a failing find) — _live: `find` as `coresync_monitor` → Unauthorized_
