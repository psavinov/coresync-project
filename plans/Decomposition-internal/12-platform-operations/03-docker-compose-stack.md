# I-12.03 · docker-compose dev stack

| Field | Value |
|-------|-------|
| **ID** | I-12.03 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.01 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.3, 11 §11.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Services: api, worker, mongo:7, redis, mailpit; optional profiles (minio, greenmail, proxy, monitoring)
- [x] 2. Seed job (value catalogue)
- [x] 3. Update `00` §4 local setup docs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: root `docker-compose.yml` with mongo:7, redis:7-alpine, mailpit, one-off `seed` (mongoimport upsert of default_values.json), api (backend image), `web` profile (SPA image). Host ports overridable via MONGO_PORT/REDIS_PORT/API_PORT.
- Verified with `-p coresync-test` on alternate ports: /health/ready ok, catalogue served, Mailpit UI 200. Docs: new §4.0 in `00-overview-run-deploy.md`.
- Worker service is added by I-12.08; minio/greenmail/proxy/monitoring profiles by their tasks. API env already carries REDIS_URL and SMTP_HOST/PORT for later tasks.

## Value

One command (`docker compose up`) starts API, worker, MongoDB, Redis, Mailpit and seeds the catalogue.

## Acceptance criteria

- [x] Fresh clone → working app in < 10 minutes

