# Redis

Alerts: `RedisDown`, `RedisMemoryHigh`, `RedisEvictions`, `RedisClientErrors`, `RateLimiterFailOpen`. Redis holds the job queues, rate-limit counters, SSE pub/sub and the scheduler locks. Shorthand (`C`, `redis`): [README](README.md).

1. **Down / client errors:** `$C ps redis`, `$C logs --since 15m redis`; `$C restart redis`. While Redis is down **rate limits are off** (fail-open) and jobs queue in the app; watch `RateLimiterFailOpen`.
2. **Memory high** (`maxmemory` with `noeviction`: at 100 % writes fail): `redis info memory`; the biggest consumer is normally a queue backlog (`redis llen coresync:email`). Drain it ([job-backlog.md](job-backlog.md)) or raise `maxmemory`.
3. **Evictions:** should be zero with `noeviction`; if not, the policy changed. Check `redis config get maxmemory-policy` and restore it.
4. After recovery confirm `redis_up == 1` and the limiter alert resolves.
