# I-12.01 · Backend Dockerfile (multi-stage, non-root, gunicorn)

| Field | Value |
|-------|-------|
| **ID** | I-12.01 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2, 00 §5.2 #1–2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Multi-stage `python:3.12-slim` + `tzdata`, non-root user
- [x] 2. Add `gunicorn` to requirements; `gunicorn -w 2 -k gthread --threads 4 main:app`
- [x] 3. `.dockerignore`
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/Dockerfile` (multi-stage python:3.12-slim + tzdata, venv in /opt/venv, non-root uid 10001, HEALTHCHECK on /health/live, gunicorn gthread with GUNICORN_WORKERS/THREADS env), `backend/.dockerignore` (excludes .env, tests, stale src/frontend).
- `gunicorn==27.0.1` added to requirements.txt. Image 208 MB. Verified: /health/live 200, /health/ready 503 without Mongo, runs as uid 10001.

## Value

The API runs the same way on any machine and in production.

## Acceptance criteria

- [x] Image < 250 MB; container passes `/health/live`

