# I-08.08 · Events service process (gevent)

| Field | Value |
|-------|-------|
| **ID** | I-08.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.07, I-12.01 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.5 option A |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `events_app.py` with only the `/events/*` blueprint
- [x] 2. `gunicorn -k gevent --worker-connections 2000`
- [x] 3. One `PSUBSCRIBE user:*` per process routing to per-user queues
- [x] 4. Compose service `events`
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Built. `src/events_app.py` (`create_app(service="events")`: only `/events/*` + health), `events/streams.py` (`StreamRouter`: one `user:*` subscription per process, background reader → per-stream queues; `session.revoked` closes matching streams; `get_router()` process-wide), `events/blueprint.py` (`/events/health`; the stream endpoint is I-08.09). The API app also serves `/events/*` in dev mode / tests / `events_in_api`. `gevent==26.9.0` in requirements; compose service `events` (gunicorn -k gevent, 2000 connections, :8001).
- ~~Open: API latency with 1,000 open streams~~ ✅ via the I-08.20 load test: with 10,000 open streams API p95 7.7 ms vs 8.7 ms baseline. Also fixed (I-12.15): the gevent worker needed `packaging`.

## Value

Long-lived streams run in their own process, so they never exhaust the API workers.

## Acceptance criteria

- [x] API latency unaffected with 1,000 open streams locally

