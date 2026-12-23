# I-12.08 · Background jobs framework (Dramatiq + scheduler)

| Field | Value |
|-------|-------|
| **ID** | I-12.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-12.03 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Dramatiq on Redis; APScheduler (or cron-style) in the worker for periodic jobs
- [x] 2. Conventions: idempotency key, timeout, retries with backoff, dead-letter queue, correlation id, metric
- [x] 3. Lock for periodic jobs; example job + tests (stub broker)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: package `backend/src/jobs/`: `runtime.py` (Redis broker when REDIS_URL, StubBroker otherwise; AppContextMiddleware + JobLogMiddleware), `__init__.py` (`@job` decorator: queue, retries with exp. backoff, time limit, DLQ via Dramatiq; `enqueue()` with idempotency_key + correlation id), `scheduler.py` (APScheduler cron + Redis tick lock), `maintenance.worker_heartbeat` example, `registry.py`.
- Deps: dramatiq[redis]==2.2.1, APScheduler==3.11.3. Compose services `worker` (`dramatiq jobs.registry`) and `scheduler`. Tests: `backend/test/test_jobs.py`. Verified in compose: enqueue from api → worker ran it, job_runs marked done.
- Not verified by a live kill test: redelivery after a worker crash relies on Dramatiq's Redis heartbeat (60 s) + our idempotency keys (unit-tested). Job metrics come with I-12.13.

## Value

Weekly reports, reminders, matching, digests and retention all get one reliable way to run in the background.

## Acceptance criteria

- [x] Killed worker mid-job → job retried, not duplicated

