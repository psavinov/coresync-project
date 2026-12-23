# Self-hosted Umami and Metabase (optional, I-14.16)

Two optional tools for richer stats without third-party analytics. They run only with the compose profile
`analytics` and are **not** part of the production stack.

| Tool | What for | URL | Data it sees |
|------|----------|-----|--------------|
| Umami 3.5 | cookieless page-view stats for a website | http://localhost:3002 | only what a site sends to it; own Postgres (`umami-db`) |
| Metabase 0.65 | ad-hoc questions and charts | http://localhost:3003 | MongoDB `events` and `metrics_daily`, read-only |

## Start

```bash
docker compose --profile analytics up -d     # umami-db, umami, metabase-mongo-user (one-off), metabase
```

The images need about 1.5 GB of disk inside Docker. Check `docker system df` first: if the Docker VM disk fills
up, MongoDB stops. Ports: `UMAMI_PORT` (3002) and `METABASE_PORT` (3003).

Outside this laptop, set `UMAMI_DB_PASSWORD`, `UMAMI_APP_SECRET` and `MONGO_ANALYTICS_PASSWORD` instead of the
committed local defaults.

## Umami

1. Open http://localhost:3002 and log in as `admin` / `umami`. Change the password straight away (Settings › Profile).
2. Settings › Websites › Add website. Umami shows a tracking `<script>` with the website id.
3. Telemetry and update checks are off (`DISABLE_TELEMETRY`, `DISABLE_UPDATES`).

Umami sets no cookies and keeps no personal data, so it doesn't need the analytics consent of the app (I-14.05).
The CoreSync SPA doesn't load the Umami script yet. Adding it would need `script-src` and `connect-src` entries in
the CSP (`frontend/coresync/scripts/write-nginx-headers.mjs`) and a product decision on whether it runs only on the
public pages.

## Metabase

1. Open http://localhost:3003 and create the admin account (stored in the `metabase-data` volume, H2 file).
2. Add a database: **MongoDB**, host `mongo`, port `27017`, database `coresync`, user `coresync_analytics`,
   password `MONGO_ANALYTICS_PASSWORD` (default `local-mongo-analytics-change-me`), authentication database `admin`.
3. Ask questions on `metrics_daily` (one document per UTC day; fields in `backend/src/analytics/metrics.py`) or on
   raw `events`.

Usage reporting and update checks are off (`MB_ANON_TRACKING_ENABLED`, `MB_CHECK_FOR_UPDATES`).

### The read-only user

`analytics/mongo-reader.js` creates the role `coresyncAnalyticsRead` and the user `coresync_analytics`. The role
allows `find` / `listIndexes` / `collStats` on `events` and `metrics_daily`, plus `listCollections`. It can't read
users, values, goals or any other personal collection, and it can't write. The `metabase-mongo-user` service runs it
as root on every `up`. It's idempotent: the password and role are reset each time, so changing
`MONGO_ANALYTICS_PASSWORD` and running `up` again rotates it. To add a collection, extend `COLLECTIONS` in the script.
Never add personal collections.

## Stop and remove

```bash
docker compose --profile analytics stop umami umami-db metabase
```

Data stays in the `umami-db-data` and `metabase-data` volumes. Remove those two volumes by name if you want them
gone.
