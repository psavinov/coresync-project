# I-12.02 · Frontend production image (static build + nginx)

| Field | Value |
|-------|-------|
| **ID** | I-12.02 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Multi-stage Node build → nginx with SPA fallback and long-cache hashed assets
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `frontend/coresync/Dockerfile` (node:24-alpine build with REACT_APP_* build args → nginxinc/nginx-unprivileged:stable-alpine on :8080), `nginx/default.conf`, `.dockerignore`.
- Verified: deep link /app/values/123 → 200 (SPA fallback), index no-cache, /assets/* immutable 1y, *.map → 404.

## Value

The built SPA can be served locally exactly as in production (headers, caching, SPA fallback).

## Acceptance criteria

- [x] Deep links load through nginx

