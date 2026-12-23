# I-12.10 · Admin endpoints for jobs (queue depth, failures, retry)

| Field | Value |
|-------|-------|
| **ID** | I-12.10 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.08, I-07.09 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /admin/jobs/queues`, `GET /admin/jobs/failed`, `POST …/{id}/retry|discard`
- [x] 2. Audit-logged
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/jobs/inspect.py` (not a job module): `RedisInspector` reads Dramatiq's keys (`coresync:<q>` waiting, `.DQ.msgs` delayed/scheduled retries, `__acks__.*.<q>` in progress, `.XQ`/`.XQ.msgs` dead letters), `StubInspector` for tests/dev; retry re-enqueues a copy with retries/traceback/ids reset, discard deletes; removal is atomic per message (404 if another admin took it). `controller/jobs_admin_controller.py`: `GET /api/v1/admin/jobs/queues`, `GET …/jobs/failed?queue=&limit=` (≤200; actor, retries, correlation id, args preview 300 chars, traceback tail), `POST …/failed/<id>/retry|discard`, all `@admin_required()` (admin.access + MFA), audited `job.retry`/`job.discard`. Tests `backend/test/test_jobs_admin.py` (stub broker end-to-end, moderator/user 403, Redis inspector on fakeredis with a fake broker: no lupa for Dramatiq's Lua); routes added to the admin matrix. Docs: `docs/runbooks/job-backlog.md` §3. No admin UI (API only).

## Value

Staff can see stuck or failed jobs and retry or discard them without shell access.

## Acceptance criteria

- [x] Only `admin.access` can call them

