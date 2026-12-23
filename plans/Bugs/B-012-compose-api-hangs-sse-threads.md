# B-012 · Compose stack: API stops answering after a few page loads (SSE streams use up its threads)

| Field | Value |
|-------|-------|
| **ID** | B-012 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · live notifications (SSE client); Ops · docker compose |
| **Found in** | docker compose stack, any `/app` page after a few reloads or tabs (found by the I-12.15 E2E suite) |
| **Related tasks** | I-08.08, I-08.13, I-08.19, I-12.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed with I-12.15. `src/util/sse.js` `eventsUrl()`: `/events/*` uses `REACT_APP_EVENTS_SERVER` when set, else the API address (production: same proxy, I-08.19). Compose `web` build arg and `Dockerfile` pass it (`http://localhost:${EVENTS_PORT}`); the E2E build uses :18001; `docs/local-development.md` path A tells `npm start` users to set it. Unit test in `notifications.test.js` [B-012]; E2E suite 20/20 with `--repeat-each 4` (was 1/8 on the navigation-after-login repro).
- Not changed: the compose API still registers `/events/*` because `DEV_MODE=true` (`app_factory.py`). An `EVENTS_IN_API=false` override for compose would make a wrong client fail fast instead of hanging; consider with I-08.19.

## Description

On the docker compose stack, the app intermittently stays on "Loading…" or shows a page with missing data; API calls simply never answer.

## Steps to reproduce

1. `docker compose up -d`, SPA against `http://localhost:8000`.
2. Log in, then reload or open `/app` pages in a few tabs within ~20 s.

## Expected

Every page loads.

## Actual

`/auth/refresh`, `/goals`, `/actions` hang (no response) until old streams time out.

## Analysis

The compose `api` service runs gunicorn `gthread` with 2 workers × 4 threads and, because `DEV_MODE=true`, also serves `/events/stream`. Each open page holds one SSE request (one thread). A closed tab's stream keeps its thread until the next heartbeat write fails (`HEARTBEAT_SECONDS = 20`), so ~8 page loads inside 20 s exhaust the pool. The separate gevent `events` service (:8001) was running but unused, since the SPA always used the API address.

## Acceptance criteria

- [x] SPA builds for compose send `/events/*` to the events service
- [x] E2E suite stable under repetition
