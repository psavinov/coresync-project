# I-14.16 · Optional: self-hosted Umami / Metabase profile

| Field | Value |
|-------|-------|
| **ID** | I-14.16 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.03 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 |
| **Owner** | — |
| **Last updated** | (done: both run locally) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Compose profile for Umami (cookieless) and Metabase on a read-only DB user
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** compose profile `analytics` in `docker-compose.yml`: `umami` (ghcr 3.5.1, :3002) + `umami-db` (postgres:17-alpine), `metabase` (v0.65.8, :3003, H2 in `metabase-data`), and a one-off `metabase-mongo-user` running `analytics/mongo-reader.js` as root. That script creates role `coresyncAnalyticsRead` and user `coresync_analytics`: read-only on `events` + `metrics_daily` only. **Verified** against the local Mongo: reads `events`, `users` read and writes are denied (Unauthorized). Guide: `docs/analytics/self-hosted.md`, linked from `docs/local-development.md`. `docker compose --profile analytics config` is valid.
- **Not verified:** Umami and Metabase containers weren't started. The Docker VM disk was full (58 GB, 100%); a first `up` failed with ENOSPC and crashed Mongo. Build cache was pruned (8.8 GB; no volumes touched) and Mongo + worker were restarted healthy, with data intact. Only ~3 GB was free, too little to pull the ~1.5 GB of images safely.
- **Next step:** free Docker disk (owner: unused images / old volumes, 281 volumes, 28 GB reclaimable, owner's call), then `docker compose --profile analytics up -d`, log in to both, add the Mongo source in Metabase, tick step 2 and mark ✅.
- **Done.** Owner approved a Docker cleanup (`docker image prune -a`, `docker volume prune`: 20.7 + 4.2 GB; VM disk 93 % → 49 %; named volumes untouched). `docker compose --profile analytics up -d` (images re-pulled): Umami heartbeat 200 and login `admin`/`umami` works (no websites yet); Metabase `/api/health` ok, setup wizard not completed (the admin account is the owner's to create); reader user re-checked from the Docker network: `events` readable, `users` read and `events` write denied. Metabase 0.65 has no `/api/setup/validate`, so the Mongo source is added in the wizard per `docs/analytics/self-hosted.md`. Note: `up` with a profile also starts the default app services.
- Out of scope (documented): loading the Umami script in the SPA needs CSP changes and a decision on public pages only.

## Value

Richer marketing-site stats and ad-hoc data exploration without third-party analytics.

## Acceptance criteria

- [x] Both run locally with documented setup

