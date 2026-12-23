# I-12.05 · Shared rate-limit store on Redis

| Field | Value |
|-------|-------|
| **ID** | I-12.05 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.03 |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §5.2 #3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Configure the limiter storage to Redis when `REDIS_URL` is set; memory otherwise
- [x] 2. Test with two workers
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `RedisRateLimiter` in `backend/src/util/rate_limit.py` (sorted set per key, fail-open on Redis errors), shared client `util/redis_client.py` (`REDIS_URL`, new config key `redis_url`), Redis readiness check (`skipped` when unset).
- Deps: redis==8.2.0, fakeredis==2.41.0 (dev). Tests in test_hardening.py / test_health.py. Verified in compose with 2 gunicorn workers: 11th login → 429; key `ratelimit:login:<ip>` in Redis.

## Value

Rate limits stay correct when more than one API worker runs.

## Acceptance criteria

- [x] Limit enforced across processes

