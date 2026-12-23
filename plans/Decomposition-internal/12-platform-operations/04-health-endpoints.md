# I-12.04 · Health endpoints `/health/live` and `/health/ready`

| Field | Value |
|-------|-------|
| **ID** | I-12.04 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6, 00 §5.2 #2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/health/live` (no deps) and `/health/ready` (Mongo, Redis, migrations applied)
- [x] 2. Tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/controller/health_controller.py` (blueprint registered in `app_factory.py`), tests in `backend/test/test_health.py`.
- Readiness checks live in `READINESS_CHECKS` (currently mongo). Redis and 'migrations applied' checks get added by I-12.05 / I-12.06.

## Value

Orchestrators and monitors can tell "process up" from "ready to serve".

## Acceptance criteria

- [x] Ready returns 503 when Mongo is down

