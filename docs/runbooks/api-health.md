# API saturation, errors and SSE

Alerts: `ApiSaturation`, `GunicornWorkerTimeouts`, `UnhandledExceptions`, `SseDeliveryLatencyHigh`, `SseConnectionsRejected`, `ServerErrors`, `AvailabilityFastBurn`, `AvailabilitySlowBurn`, `LatencySloBreach` (thresholds: [alerts.md](../observability/alerts.md)). Shorthand (`C`): [README](README.md).

- **`ServerErrors` (more than 5% of requests answer 5xx):** `$C logs --since 10m api` for the exception, `UnhandledExceptions` for the class, `/health/ready` for Mongo or Redis; a dependency down is fixed in [mongo.md](mongo.md) or [redis.md](redis.md) first. Roll back a bad release with [deploy-rollback.md](deploy-rollback.md).

1. **Look first:** Grafana *Service health* (5xx ratio, p95, saturation, exceptions by class) and *API endpoints* for the route that is slow or failing.
2. **Recent release?** If the errors began with a deploy, roll back ([deploy-rollback.md](deploy-rollback.md)).
3. **Saturation or worker timeouts:** `$C logs --since 15m api | grep -iE "timeout|error"`; slow Mongo (`MongoPoolWaitHigh`, [mongo.md](mongo.md)) or a slow dependency is the usual cause. Scale: `$C up -d --no-build --scale api=2 api`.
4. **Unhandled exceptions:** the class is in the alert; the traceback is in `$C logs api`. Fix forward or roll back.
5. **SSE rejected / slow:** check the `events` service logs and Redis ([redis.md](redis.md)); connection limits are per user and global.
