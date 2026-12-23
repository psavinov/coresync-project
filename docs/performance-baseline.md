# API performance baseline (k6)

Load test of the key API flows (I-12.18, plans/12 §12.8). Run it for every release candidate and add a row to the
results table. Budget: **p95 < 300 ms per flow at 200 req/s** (login < 800 ms: bcrypt is slow on purpose),
< 1 % failed requests.

## Running it

```sh
scripts/load/run_k6.sh                                   # 200 req/s for 60 s, 20 users
RATE=400 DURATION=30s K6_USERS=20 scripts/load/run_k6.sh  # find the knee
```

It uses the isolated E2E stack (`coresync-e2e`, its own database; see `frontend/coresync/e2e/README.md`) and needs
Docker only: `seed` inserts throwaway users, then `grafana/k6` runs `scripts/load/k6/baseline.js` inside the compose
network. Its setup creates, per user and through the API, 3 values × 2 goals × 2 daily actions started three weeks
ago with 14 days of check-ins. Exit status is non-zero when a budget is missed. Raw summaries:
`scripts/load/results/k6-*.json` (git-ignored). Close other heavy work first (builds, browsers): the numbers are
only comparable on a quiet machine.

| Flow | Share of requests | Requests |
|------|------------------:|----------|
| canvas | 45 % | `GET /users/:id/values`, `/goals`, `/actions` (parallel, like the app shell) |
| today | 25 % | `GET /users/:id/actions/due-today`, `/inbox/unread-count` |
| report | 15 % | `GET /users/:id/report` (v2, computed per call) |
| refresh | 12 % | `POST /auth/refresh` (cookie rotation; each virtual user logs in once first) |
| login | 3 % | `POST /auth/login` (bcrypt cost 12) |

The live-notification stream has its own test: `scripts/load/run_sse_load.sh` (I-08.20; 10k streams, p95 3 ms).

## Results

Local stack defaults: API = gunicorn 2 workers × 4 threads (`GUNICORN_WORKERS`, `GUNICORN_THREADS`), one container,
MongoDB 7 and Redis 7 in Docker. p95 / p99 in ms, setup requests excluded.

| Date | Build | Machine | Rate (achieved) | canvas | today | report | refresh | login | Failed | Budget |
|------|-------|---------|-----------------|--------|-------|--------|---------|-------|-------:|--------|
| | `5357b68` | 10 cores, 16 GB, Docker Desktop | 200 (200.1) for 60 s | 9.3 / 39.0 | 7.1 / 35.4 | 12.1 / 37.6 | 6.2 / 9.4 | 251 / 276 | 0 % | ✔ |
| | `5357b68` | same | 400 (400.2) for 30 s | 201 / 1590 | 124 / 1213 | 181 / 1561 | 62 / 1436 | 640 / 1867 | 0 % | ✔ (p95), p99 > 1 s |
| | `5357b68` | same | 800 (521) for 30 s | 24 315 / 26 194 | 7 544 / 13 610 | 9 957 / 26 124 | 6 633 / 8 449 | 9 125 / 26 304 | 0 % | ✘ saturated |
| | `67cb784` | same, 150 seeded users | 200 (200.0) for 60 s | 12.7 / 344 | 10.7 / 310 | 17.0 / 199 | 10.0 / 20.5 | 282 / 772 | 0 % | ✔ (p95); p99 up, other work running (BR-01) |

**Reading:** at the launch target (200 req/s) every flow is an order of magnitude inside the budget.
One API container saturates at about **500 req/s**: queues build up from ~400 req/s (p99 above 1 s). Login is the
most expensive request (~250 ms of CPU for bcrypt), so a login burst eats worker threads first. Scale out with more
API containers or `GUNICORN_WORKERS` (one per core) before raising threads.

## List-query review (I-12.19)

Every read made while serving a GET request in the backend test suite (4.6k reads, 221 distinct query shapes) was
explained against an empty database carrying exactly the migrations' indexes:

```sh
cd backend
CAPTURE_QUERIES=/tmp/q.jsonl .venv/bin/python -m pytest -q
.venv/bin/python scripts/explain_queries.py /tmp/q.jsonl --uri "mongodb://root:<pw>@localhost:27017/?authSource=admin"
```

Before: 18 collection scans on user-sized collections. Migration 0050 (`LIST_QUERY_INDEXES`) added 10 indexes (the
moderation list, "were these two ever contacts", per-user schedules and passkey challenges in export/erasure, admin
error/CSP lists, the catalogue cache-version read). After: none. The 9 scans left read collections bounded by
configuration or the catalogue (roles, flags, suggestion templates loaded whole and cached, analytics
salts, schema_migrations). Rerun the two commands after adding a list endpoint; the script exits 1 on a new scan.
