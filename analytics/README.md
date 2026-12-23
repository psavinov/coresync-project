# Analytics database access

[`mongo-reader.js`](mongo-reader.js) creates the read-only MongoDB user for Metabase. It can read only the pseudonymous collections `events` and
`metrics_daily`, never users, values or goals. The `metabase-mongo-user` service runs it when the `analytics` Compose profile starts.

Setup of Umami and Metabase: [self-hosted analytics](../docs/analytics/self-hosted.md). How events are recorded:
[`backend/src/analytics/`](../backend/src/analytics/README.md).
