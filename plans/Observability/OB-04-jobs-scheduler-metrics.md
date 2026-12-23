# OB-04 · Background jobs, queues and periodic-job freshness

| Field | Value |
|-------|-------|
| **ID** | OB-04 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 1 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-02, BR-04, plan 12 §12.4, docs/runbooks/job-backlog.md |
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

- Code, tests and docs are committed (`[OB-04]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

Know when jobs back up, die, or silently stop running (nightly analytics, retention, backups, digests).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Queue depth: `coresync_jobs_queue_depth{queue,state}` (ready = LLEN of `dramatiq:<queue>`, delayed = `.DQ`, dead = `.XQ`), read at scrape time in the worker's metrics process (cheap Redis calls), not per message
- [x] Oldest job age per queue (`enqueued_at` of the head message) if the broker allows it cheaply; otherwise approximate from `dramatiq_messages_inprogress` and queue depth trend — _N/A: the dramatiq Redis broker keeps no enqueue-time index; depth plus `dramatiq_messages_inprogress` trend is used_
- [x] Periodic jobs: a middleware writes `coresync_job_last_success_timestamp_seconds{job}` and `…_last_duration_seconds{job}` for actors listed in `PERIODIC_JOBS` (+ per-user dispatchers); `{job}` is the actor name from a closed list
- [x] Scheduler: `coresync_scheduler_last_tick_timestamp_seconds`; worker: `coresync_worker_heartbeat_timestamp_seconds{worker}` from the existing `worker_heartbeat` job
- [x] Verified: 4 queues (`default`, `email`, `analytics`, `webhooks`) and **25** entries in `PERIODIC_JOBS`; size the `job` label for ≤ 30. Several jobs are deliberate no-ops without config (`read_bounce_mailbox`, `read_support_mailbox`, `refresh_suggestion_embeddings`): they still record a success so `JobOverdue` measures the scheduler, not the feature
- [x] Scheduler ticks lost to the Redis lock or to enqueue errors: `coresync_scheduler_enqueue_failures_total` (no labels) in `tick()`, so a Redis outage that stops periodic work is visible before `JobOverdue` fires
- [x] Check dramatiq's own metrics are scraped for every worker replica (dns_sd), and that the `queue_name`/`actor_name` label values are bounded (actors ≈ 40)
- [x] Per-user schedule backlog: gauge of overdue `schedules` rows by `kind` (digest, weekly report, reminders) from the business exporter (OB-12) or a cheap count here; decide and note in the Catalog — _decision: owned by the business exporter (OB-12); nothing here_
- [x] Define each periodic job's expected interval (table in the Catalog) — input for the OB-14 `JobOverdue` alert

## Outputs

- Queue/job metrics + tests (fake Redis, StubBroker)
- Table: periodic job → expected interval → alert threshold

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

`jobs/observability.py`: a middleware records `job_last_success_timestamp_seconds` / `job_last_duration_seconds` for the 25 periodic jobs (also in a Redis hash so a restart keeps them), a sampler thread in the worker sets `jobs_queue_depth{queue,state}` every 15 s, the scheduler records its last tick and `scheduler_enqueue_failures_total` and serves its own `/metrics` on :9194, `worker_heartbeat` sets its gauge. Prometheus now scrapes every worker replica (`dns_sd`) and the scheduler. The expected-interval table is in `docs/observability/metrics.md`.

## Acceptance criteria

- [x] Stopping the scheduler makes `last_success` age grow in a test — _live: scheduler stopped, `up{job="scheduler"}` went 0 and `time()-job_last_success_timestamp_seconds` kept growing (164 s for one job)_
- [x] Dead-letter growth is visible within one scrape
- [x] No per-user or per-message label exists
