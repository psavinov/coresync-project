# I-08.20 · SSE metrics and local load test

| Field | Value |
|-------|-------|
| **ID** | I-08.20 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.09, I-12.13 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.7, §8.8 phase 6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Metrics: open streams, delivery latency, reconnects
- [x] 2. k6/Locust SSE script: 10k streams on 2 events containers, p95 < 1 s
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. **Metrics** (`backend/src/events/metrics.py`, created by `util/metrics.init_metrics` for api + events): `coresync_sse_delivery_latency_seconds` (publish → frame handed to the server; `notifications/service._publish` stamps `published_at`), `coresync_sse_connections_total{outcome=opened|unauthorized|rejected}`, `coresync_sse_reconnects_total` (Last-Event-ID), `coresync_sse_events_sent_total{event}`, `coresync_sse_streams_closed_total{reason=client_gone|replaced|revoked|reauth|shutdown}`, plus the existing `coresync_sse_open_streams`. Grafana row "Live notifications (SSE)" (4 panels); Prometheus discovers every events container by DNS.
- **Load tool** (Python + gevent instead of k6/Locust: k6 has no SSE without a custom build, and the API image already has gevent/redis/pymongo): `scripts/load/sse_load.py`, `docker-compose.sse-load.yml` (events without host port, `SSE_MAX_STREAMS_PER_IP`, nofile 65536), `run_sse_load.sh` (E2E stack, `--scale events=2`, `run --no-deps`, restores 1 container). New knobs: `SSE_MAX_STREAMS_PER_IP` (config), `EVENTS_WORKER_CONNECTIONS` (compose, default 2000; load uses 6000). Router per-IP limit is now O(1) (`_per_ip` counter) instead of a scan of all streams.
- **Result** (MacBook, Docker Desktop 7.6 GB; `scripts/load/results/sse-<timestamp>.json`): 10,000/10,000 streams on 2 events containers, connected in 10.1 s (per-stream p95 0.57 s at 1,000 new/s); 6,887 events published (887 steady at 50/s + 3 bursts of 2,000), **34,435 frames received, 0 lost, 0 dropped streams; latency p50 0.3 ms, p95 3.0 ms, p99 9.4 ms, max 35 ms** (target p95 < 1 s ✅). API `GET /users/<id>/values` p95 7.7 ms during vs 8.7 ms before. Per events container ≈ 255 MB, CPU ≤ 25 % during bursts; Redis < 7 %. Server-side histogram agreed (p95 4.8 ms in a 2,000-stream run).
- Lesson: with one container and 2,000 connections per gevent worker, streams beyond the limit queue and time out (first run: 6,000 opened, 4,000 timeouts) → size `--worker-connections` per container and scale out.
- Tests: `test_event_stream.py` (metrics across connect/frames/latency/close; per-IP limit from config), `test_event_streams.py` (per-IP counter); helper `unstamped()` for published messages. Backend 1007 passed.

## Value

Shows how many streams are open and how fast notifications arrive, and proves capacity before launch.

## Acceptance criteria

- [x] Load-test results recorded in the resume notes

