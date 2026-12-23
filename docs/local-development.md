# Running and testing CoreSync locally

Two ways to run the whole app. **A (Docker Compose)** is the reference setup; it was run for real,
twice (every service healthy, `scripts/smoke_api.py` passes, the Community walkthrough below works, and the Playwright suite runs against it — see
[E2E](#browser-end-to-end-tests-playwright)). **B (no Docker)** uses Homebrew services and was verified end to end:
migrations, API, worker, scheduler, `/health/ready`, and the full API smoke flow.

## What has to run

| Piece | Needed for | Compose service | Port |
|-------|-----------|-----------------|------|
| MongoDB 9 | everything | `mongo` | 27017 |
| Migrations (one-off) | schema, indexes, suggestion catalogue seed | `migrate` | — |
| API (Flask) | the app; also serves `/events/*` (live inbox) when `DEV_MODE=true` | `api` | 8000 |
| Redis 7 | rate limits shared across processes, live notifications pub/sub, job queue | `redis` | 6379 |
| Worker (Dramatiq) | queued jobs: emails, weekly reports, digests, morning summary, custom-value embeddings (own image `coresync-worker`, see below) | `worker` | — |
| Scheduler | periodic jobs: reminders every minute, weekly reports, digests, retention, morning summary | `scheduler` | — |
| Mailpit | catches every email (verification, reminders, digests) — UI at http://localhost:8025 | `mailpit` | 8025 / 1025 |
| Events service | optional locally (separate SSE process, as in production) | `events` | 8001 |
| SPA (dev) | the UI with hot reload | — (`npm start`) | 3000 |
| SPA (prod image) | production-like nginx build | `web` (profile `web`) | 8080 |
| Object storage (S3) | only to try the s3 backend (I-05.11); GridFS in Mongo is the default. Live check: `STORAGE_TEST_ENDPOINT=http://localhost:9000 pytest backend/test/test_storage.py -k live` | `s3` (profile `storage`, RustFS) | 9000 |
| GreenMail | only to test bounce handling (I-11.10) and the support mailbox (I-11.13, user `support`) | `greenmail` (profile `mail`) | 3025 / 3143 |
| Postfix + OpenDKIM | our own outgoing mail server, DKIM-signs and relays to Mailpit (I-11.14) | `postfix` (profile `postfix`) | 2525 |
| Reverse proxy | HTTPS + HTTP/2 edge, `/events/*` unbuffered (I-08.19) | `proxy` (profile `proxy`) | 8443 |
| Prometheus + Alertmanager + Grafana | metrics, alerts, dashboards (I-12.13, OB-02…OB-21) | `prometheus`, `alertmanager`, `grafana` (profile `monitoring`) | 9090 / 9093 / 3001 |
| Umami + Metabase | optional web stats and ad-hoc analytics (I-14.16), [guide](analytics/self-hosted.md) | `umami`, `umami-db`, `metabase` (profile `analytics`) | 3002 / 3003 |

`docker compose --profile <name> up -d` also starts the default services; name the services
(`… up -d umami metabase`) to start only those (and what they depend on).

Minimum to click through the app: **mongo + migrations + API + SPA**. Without Redis the API still works (in-memory
rate limits, in-process pub/sub), but reminders, emails and weekly reports need **redis + worker + scheduler**.

## A. Docker Compose

```sh
docker compose up -d --build          # mongo, redis, mailpit, migrate, api, events, worker, scheduler
docker compose ps                     # all "running"/"healthy"; migrate "exited (0)"
curl -s localhost:8000/health/ready   # {"status": "ok", "checks": {"mongo": "ok", "redis": "ok", "migrations": "ok"}}

cd frontend/coresync && npm ci
REACT_APP_CORESYNC_SERVER=http://localhost:8000 REACT_APP_EVENTS_SERVER=http://localhost:8001 npm start   # :3000
```

Point `REACT_APP_EVENTS_SERVER` at the events service as above. Otherwise the live inbox streams (`/events/*`) go
to the compose API, whose small gunicorn thread pool they use up: after a few reloads or tabs every API call hangs
(B-012). The `web` profile image is built with it already. Production doesn't need it: the reverse proxy routes
`/events/*` (I-08.19).

**Production-like edge** (I-08.19): `docker compose --profile proxy up -d --build` adds nginx on
https://localhost:8443 (`PROXY_PORT`): HTTP/2, a self-signed certificate (made once, kept in the `proxy-certs` volume),
`/events/*` to the events service unbuffered with a 1 h read timeout, everything else to the API. Point the SPA at it
with `REACT_APP_CORESYNC_SERVER=https://localhost:8443` and no `REACT_APP_EVENTS_SERVER`, and open
https://localhost:8443/health/live once to accept the certificate (or trust it: `docker compose cp
proxy:/certs/localhost.crt .` and add it to the keychain). Config: `proxy/default.conf`. `scripts/proxy_idle_check.sh`
checks that a stream survives 5.5 minutes idle through it and still gets an event (`IDLE_SECONDS=30` for a quick run,
`E2E=1` against the E2E stack, proxy on :18443). Behind it the API sees the proxy's address unless `TRUST_PROXY=true`.

Optional: `docker compose --profile web up -d` (production SPA on :8080, already allowed by CORS; it sends the enforced CSP
and security headers from `src/security/headers.js`, I-13.02; build with `--build-arg CSP_ENFORCE=false` for report-only);
`docker compose --profile mail up -d greenmail` for bounces and support mail; `docker compose --profile postfix up -d postfix` for
our own signing mail server (I-11.14: send the app's mail through it with `APP_SMTP_HOST=postfix APP_SMTP_PORT=25
docker compose up -d`; `scripts/check_dkim.sh` checks a signed message verifies against the test key made on first
start, kept in the `dkim-keys` volume; `scripts/check_mail_relay.sh` checks that only the app network may relay, SF-028;
config in `mail/`); `docker compose --profile monitoring up -d` for
metrics (see [Metrics](#metrics-prometheus--grafana)). Stop with `docker compose down` (add `-v` to wipe data).

Config comes from `x-api-env` in `docker-compose.yml`; override on the command line or in a git-ignored `.env` next
to it: `SECRET_KEY` (a dev default is set — change it for anything shared), `GOOGLE_CLIENT_ID` (Google sign-in; empty
disables it), `ADMIN_IP_ALLOWLIST` (optional, for `/api/v1/admin/*`), `DATABASE_NAME`, `MONGO_PORT` / `REDIS_PORT` / `API_PORT` if a port is taken.

**Data-store credentials** (B-028). MongoDB runs with `--auth`: a `root` user for admin work and the app user
`coresync` with `readWrite` on `DATABASE_NAME` only (created by `mongo/initdb/10-app-user.js`); Redis needs a password.
The local defaults (`MONGO_ROOT_PASSWORD`, `MONGO_APP_PASSWORD`, `REDIS_PASSWORD`, all `local-…-change-me`) can be
overridden like the rest; the API refuses them outside dev mode. Passwords go into URIs, so keep them URL-safe
(`openssl rand -hex 24`).

- A `mongo-data` volume created **before authentication was added** has no users: run `scripts/mongo_enable_auth.sh` once
  (`scripts/mongo_enable_auth.sh e2e` for the E2E stack, or `npm run e2e:reset` to start it empty). Fresh volumes are
  set up automatically.
- A `mongo-data` volume last used by MongoDB 7 has to go through 8.0 once: [runbook](runbooks/mongo.md#upgrade-from-mongodb-7-to-9).
- From the host (Compass, `mongosh`, scripts): `mongodb://coresync:local-mongo-app-change-me@localhost:27017/?authSource=admin`,
  Redis `redis://:local-redis-change-me@localhost:6379/0`. Inside the containers `docker compose exec redis redis-cli`
  signs in by itself (`REDISCLI_AUTH`); for Mongo use the `mongo()` helper in `docs/runbooks/README.md`.
- Production: the same users with secret-store passwords, Mongo and Redis on a private network only (no published
  ports), and TLS wherever traffic leaves the host (`tls=true` in `MONGO_URI`, `rediss://` for Redis).

## B. Without Docker (macOS, Homebrew)

```sh
brew tap mongodb/brew && brew install mongodb-community redis python@3.13   # verified with MongoDB 8.0, Redis 7.2
brew services start mongodb-community && brew services start redis

make install                          # backend/.venv (Python 3.13) from the hashed lockfile + npm ci
cp backend/.env.example backend/.env  # then set at least:
#   SECRET_KEY=<python -c "import secrets;print(secrets.token_urlsafe(48))">
#   REDIS_URL=redis://localhost:6379/0
#   EMAIL_BACKEND=console   (emails printed in the API log; verified)  — or Mailpit: brew install mailpit,
#                           brew services start mailpit, SMTP_HOST=localhost (UI http://localhost:8025)
#   API_BASE_URL=http://localhost:8000   APP_BASE_URL=http://localhost:3000

cd backend/src
../.venv/bin/python -m migrations upgrade        # 56 migrations on an empty db, seeds 120 catalogue values
../.venv/bin/python main.py                      # API on 127.0.0.1:8000 (DEV_MODE=true also serves /events/*)
../.venv/bin/python -m dramatiq jobs.registry --processes 1 --threads 4    # second terminal
../.venv/bin/python -m jobs.scheduler                            # third terminal

cd frontend/coresync && REACT_APP_CORESYNC_SERVER=http://localhost:8000 npm start   # fourth terminal
```

Use `backend/.venv/bin/python`, not the system `python3` (3.9 from Xcode here; the backend needs 3.13 —
`make install` picks `python3.13`). Call tools as `.venv/bin/python -m <tool>` (`dramatiq`, `piptools`, `pytest`): the
venv's console scripts may still point at the old project folder until you rebuild it with `make install`. If your shell exports
`PYTHON=…`, the scripts here don't read it (`scripts/restore.sh` uses `CORESYNC_PYTHON`).

## Checking that it works

1. `curl -s localhost:8000/health/ready` → `mongo`, `redis`, `migrations` all `ok`.
2. `backend/.venv/bin/python scripts/smoke_api.py` (`BASE=http://localhost:8000`) → 15 steps `ok`, "smoke flow
   passed": sign-up with the ALTCHA proof of work, value → goal → daily action, due today, check-in, report v2,
   weekly-review snapshot, morning-summary preference, value reorder, cookie refresh, inbox, account deletion.
3. Test accounts with sample data: [`testplans/test-users/`](../testplans/test-users/README.md) (`-n 5` makes five).
4. In the browser (http://localhost:3000): sign up (the verification email is in Mailpit), add a value from the
   catalogue, a goal and an action, check it in on Today, open Report, History, Weekly review and Map (desktop).
5. Offline/PWA only works on a production build: `npm run build && npm run preview` (port 3000), then DevTools →
   Application → Service workers, and "Offline" to see Today offline: check-ins are queued on the device and sync when you go back online (I-15.12, docs/pwa-offline-check-ins.md).

## Automated checks

| Command | What |
|---------|------|
| `make check` | lockfiles, ruff, pytest (coverage ≥ 90 %), eslint/stylelint, vitest + coverage, i18n, contrast, pip-audit, Bandit, npm audit, gitleaks, build budgets |
| `SKIP_GITLEAKS=1 make check` | the same without gitleaks (needs the binary or Docker) |
| `cd backend && .venv/bin/python -m pytest -q` | backend tests only (mongomock + fakeredis; no services needed) |
| `cd frontend/coresync && npm run -s test:coverage` | frontend tests only (jsdom; no services needed) |
| `make lighthouse` | Lighthouse ≥ 90 on the public pages (local Chrome) |
| `make e2e` | Playwright browser tests against the isolated compose stack `coresync-e2e` (Docker) |
| `make image-scan` | build the api + web images, Trivy scan (fails on fixable CRITICAL CVEs; accepted ones go in `.trivyignore` with a reason) and SBOMs (SPDX + CycloneDX, syft) into `build/security/` (Docker) |
| `make lock` | regenerate the hashed Python lockfiles after editing `backend/requirements*.txt` |

The unit suites need no running services.

## Metrics (Prometheus + Grafana)

```sh
docker compose --profile monitoring up -d     # adds prometheus (:9090) and grafana (:3001)
docker compose --profile analytics up -d      # adds umami (:3002) and metabase (:3003), see docs/analytics/self-hosted.md
open http://localhost:3001                     # "Admin home" (anonymous view; admin/admin to edit)
```

Local Grafana logs in as **`admin` / `admin`** (or `GRAFANA_ADMIN_PASSWORD`) and lets anyone on the machine view without
login. That's for this laptop only: the production override turns anonymous access off and needs SSO and secret files
(`docs/observability/grafana.md`). The first `up` builds the `coresync-grafana` image (`monitoring/grafana/image`).

With `METRICS_ENABLED=true` (the compose default) the API and the events service serve `GET /metrics` and the worker
serves dramatiq's metrics on :9191 inside the compose network. The dashboard shows requests/s, the 5xx ratio and
p50/p95/p99 latency, rate/errors/p95 per endpoint (`url_rule`), jobs per actor with failures, retries and p95
duration, open SSE streams, and scrape targets that are down (21 dashboards in 6 folders now: [observability/dashboards.md](observability/dashboards.md)). Prometheus keeps 7 days (`prometheus-data` volume); alert mails land in Mailpit (http://localhost:8025), Alertmanager UI http://localhost:9093. Overview and ports: [observability/README.md](observability/README.md). An older Mongo volume has no monitoring user: `mongodb_up` stays 0 until `scripts/mongo_enable_auth.sh` (or the `20-monitor-user.js` step of it) has run.

- Names: the full list with labels and value lists is `monitoring/metrics.md` (generated from
  `backend/src/metrics/definitions.py`; `make metrics-check` keeps it in sync). HTTP: `coresync_http_request_duration_seconds{service,method,status_class,url_rule}`
  (`url_rule` without the `/api/v1` prefix) and `coresync_http_request_total{service,method,status}`; then SSE, jobs
  (`coresync_jobs_queue_depth`, `coresync_job_last_success_timestamp_seconds`), Mongo, e-mail/webhook/storage, AI,
  frontend errors, plus dramatiq's own `dramatiq_*`. Code: `backend/src/metrics/`, `util/metrics.py`, `jobs/runtime.py`;
  config in `monitoring/`. Adding one: `docs/observability/adding-a-metric.md`.
- The `monitoring` profile also starts `mongodb-exporter` (monitoring-only Mongo user, created by
  `mongo/initdb/20-monitor-user.js`; an older volume gets it from `scripts/mongo_enable_auth.sh`), `redis-exporter`,
  `blackbox` (targets: `monitoring/blackbox-targets.yml`), `node-exporter` and `cadvisor`; none publishes a port.
  Backup freshness: `NODE_TEXTFILE_DIR=./build/node-textfile scripts/backup.sh` writes
  `coresync_backup_last_success_timestamp_seconds` for node-exporter. Series measurement: `docs/observability/baseline.md`.
- Business metrics (OB-12): the `monitoring` profile also runs `metrics-exporter` (`python -m metrics_exporter`, :9192,
  scrape job `business` every 60 s) on its own Mongo user, which `metrics-mongo-user` creates on every `up`
  (`mongo/initdb/30-metrics-user.js`). Plan statistics come from the hourly `aggregate_plan_stats` job; to fill them at
  once: `docker compose exec worker python -c "from jobs.analytics import aggregate_plan_stats as j; j.fn()"`.
  Small buckets (< 5 users) are absent on purpose (k-anonymity, `docs/privacy/business-metrics.md` §5).
- The API runs 2 gunicorn workers, so it uses multiprocess mode (`PROMETHEUS_MULTIPROC_DIR`, prepared by
  `backend/src/gunicorn.conf.py`).
- Outside dev mode `METRICS_ENABLED` needs `METRICS_TOKEN` (≥ 16 characters, sent as `Authorization: Bearer`), and the
  public proxy must not route `/metrics`. The scheduler serves its own metrics on :9194 (internal).

## Avatars (I-05.12)

Settings › Profile › Profile picture uploads straight from the browser to storage, then the API re-encodes it (256 px
WebP, metadata removed). With the default GridFS storage nothing needs setting up. With the s3 backend
(`docker compose --profile storage up -d s3`, `STORAGE_BACKEND=s3 STORAGE_ENDPOINT=http://s3:9000
STORAGE_PUBLIC_ENDPOINT=http://localhost:9000 STORAGE_CREATE_BUCKET=true`) the API also gives the bucket a CORS
rule for `CORS_ORIGINS` on start, and the SPA build needs `REACT_APP_STORAGE_SERVER=http://localhost:9000` so its CSP
allows the uploads and the redirected picture URLs (compose passes `STORAGE_PUBLIC_ENDPOINT` through). In production
set the bucket's CORS rule (PUT and GET from the SPA origin) with the platform.

## API paths (I-15.01)

Everything is served under `/api/v1` (the SPA calls only those); the old paths still answer for one release with
`Deprecation`, `Sunset` and `Link: rel="successor-version"` headers. `LEGACY_API_PATHS=redirect` makes them 308 to
`/api/v1`, `off` turns them off. `make backend` runs the test suite against both (`TEST_API_PATHS=legacy` for the
old ones). Details: [docs/api/versioning.md](api/versioning.md).

The OpenAPI 3.1 spec is generated from the code at `GET /api/v1/openapi.json` (public routes). In dev mode (or
with `API_DOCS=true`, e.g. on staging; never in production) `/api/v1/docs` shows it with Redoc, including the staff
routes (`/api/v1/openapi.json?staff=1`). Details: [docs/api/openapi.md](api/openapi.md).

## Community (social features, plan 06)

Community (Discover, invites, contacts, chat) is behind the `social` rollout flag, which is seeded **off**. To try
it locally, turn the flag on for everyone and make two test accounts eligible: 18+ (date of birth at sign-up),
verified email (Mailpit), **account at least 7 days old**, at least 3 values. Then in Settings › Social & privacy
turn on matching for both. Worker + scheduler then build their lists within a few minutes (derived signals,
then matching, each run every minute; verified: about 2.5 minutes).

```sh
docker compose exec -T mongo mongosh --quiet -u root -p local-mongo-root-change-me --authenticationDatabase admin coresync --eval '
db.flags.updateOne({_id: "social"}, {$set: {enabled: true, rollout: 100, "targeting.cohorts": []}});
db.flag_settings.updateOne({_id: "global"}, {$inc: {version: 1}}, {upsert: true});
db.users.updateMany({email: {$in: ["a@example.com", "b@example.com"]}}, {$set: {create_date: new Date(Date.now() - 8 * 864e5)}})'
```

Sending chat messages is a paid feature (`social.chat`): `docker compose exec api python -m scripts.grant_role --email
a@example.com --role premium --note "local testing"` (without Docker: `cd backend/src && ../.venv/bin/python -m
scripts.grant_role …`); free users can still read and mark read. Free plans also see 3 Discover pages a day. Chat polls
every 5 s; with the events service up, new messages arrive over SSE at once (I-06.26). Without the flag change the
Community link stays hidden and `/app/community` redirects to Today.

## Matching load test (100k users)

`backend/.venv/bin/python backend/scripts/matching_load_test.py --users 100000 --workers 8` (I-06.25) generates
synthetic users into `<DATABASE_NAME>_loadtest`, runs the nightly matching path in chunks like the job, prints
p50/p95 per user and PASS/FAIL against 10 minutes, then drops the database (`--keep` to keep it). The compose app
user may not create that database: point `MONGO_URI` at a MongoDB where it may (e.g. a throwaway
`mongod --dbpath <tmp> --port 27018`). Baseline (laptop, local mongod): 44,863 active users in 8.0 min;
the database, not the workers, is the limit.

## Live notifications load test (SSE)

```sh
scripts/load/run_sse_load.sh                         # 10,000 streams on 2 events containers (≈ 2 min)
EVENTS_SCALE=1 scripts/load/run_sse_load.sh --streams 1000 --burst-rounds 1   # quick check
```

Runs on the E2E stack (project `coresync-e2e`): scales `events` to 2 containers without host ports
(`scripts/load/docker-compose.sse-load.yml`), then `scripts/load/sse_load.py` inside the compose network seeds
throwaway users, opens the streams, publishes `load.ping` events through Redis (steady rate + bursts of one per
user) and records connect time, lost frames, send → receive latency and API latency before/during. Results go to
`scripts/load/results/sse-*.json` (git-ignored); the events service is put back to one container afterwards.
With the `monitoring` profile up, the Grafana row "Live notifications (SSE)" shows the same from the server side.
Baseline (laptop, Docker Desktop): 10,000/10,000 streams in 10 s, 34,435 frames, 0 lost, p95 3 ms,
p99 9 ms; API p95 7.7 ms during load vs 8.7 ms before; ≈ 255 MB and ≤ 25 % CPU per events container.

## API load baseline (k6)

`scripts/load/run_k6.sh` drives login/refresh, the canvas, Today and the report at 200 req/s on the isolated E2E stack
and checks p95 < 300 ms (I-12.18). Procedure and the per-release results table: `docs/performance-baseline.md`.

## Browser end-to-end tests (Playwright)

```sh
cd frontend/coresync && npx playwright install chromium   # once
npm run e2e          # starts the E2E stack (project coresync-e2e), builds the SPA for it, runs e2e/tests
```

The E2E stack is the same `docker-compose.yml` with `frontend/coresync/e2e/e2e.env`: its own database, volumes and
ports (API :18000, events :18001, Mailpit :18025, SPA :3100), so it runs next to your everyday stack without touching
its data. Five journeys: sign-up + email verification via Mailpit, value → goal → action → check-in → report,
report/history/weekly review, notifications (live over SSE), theme + language sync. Green in ≈ 20 s once the
stack is up. More in [`frontend/coresync/e2e/README.md`](../frontend/coresync/e2e/README.md). Backups and restores: [`docs/runbooks/backup-restore.md`](runbooks/backup-restore.md).

## Suggestion embeddings (worker)

Custom values ("Staying in shape", "Душевное спокойствие") are mapped to the nearest catalogue values by meaning with
a local multilingual sentence model (`paraphrase-multilingual-MiniLM-L12-v2`, I-03.18). Only the worker runs it:

- The `worker` service builds `backend/Dockerfile --target worker` (`coresync-worker`, ≈ 1.8 GB: CPU-only torch,
  transformers and the model files, baked in at build time; the API image stays ≈ 250 MB). It runs offline
  (`HF_HUB_OFFLINE=1`, files loaded with `local_files_only`).
- `SUGGESTIONS_EMBEDDINGS=on` (compose default) makes the API queue a mapping job when a custom value is created or
  renamed; `refresh_suggestion_embeddings` runs hourly (template vectors, then stale maps). Run it by hand after an
  import: `docker compose exec worker python -c "from app_factory import create_app; from jobs.suggestions import
  refresh_suggestion_embeddings as r; create_app().app_context().push(); print(r.fn())"`.
- Without the worker image (venv runs, tests) the setting is off and suggestions use the keyword mapping.
- Packages: `backend/requirements-embeddings.txt` → `make lock-embeddings` (compiled in a Linux container).
- Accuracy check: `python backend/scripts/fetch_embeddings_model.py <dir>` once, then
  `python backend/scripts/eval_custom_value_mapping.py --model-dir <dir> --misses` (labelled sample in
  `backend/test/data/custom_value_mapping_sample.yaml`), or run it inside the worker image.
- Ranking data: `docker compose exec -T api python - < backend/scripts/suggestion_acceptance_report.py` prints
  acceptance per template (distinct users, read-only) and whether there is enough data to tune the ranking
  (`PRIOR_WEIGHT`, `TUNING_MIN_TEMPLATES` in `suggestions/events.py`).
- After content changes: `docker compose cp content/suggestions api:/tmp/suggestions-content` then
  `docker compose exec -e SUGGESTIONS_CONTENT_DIR=/tmp/suggestions-content api python -m suggestions.importer`
  (the image does not ship `content/`), then rerun `refresh_suggestion_embeddings` as above.

## AI coaching (plan 16)

Optional, off by default for every user. The only back-end is the in-house `rules` engine (no model, no network
call), so nothing needs configuring. To try it: Settings › Social & privacy (AI suggestions) → on, and a plan with AI
drafts (`python -m scripts.grant_role --email a@example.com --role premium --note "local testing"`; Free gets
3 a day). Then "Improve with AI" in the goal editor, "Explain" on report value cards, AI ideas for a custom
value under "Need inspiration?", and the weekly recap after Sunday's snapshot. Kill switch: the `ai_kill_switch` flag
or `AI_DISABLED=1`. Offline quality check: `make ai-evals` (≈ 4 s; [docs/ai/README.md](ai/README.md#evals-i-1610)).

## Known gaps for local runs

- **gitleaks** has not been run yet (needs Docker or the binary): `make gitleaks`.
- **Google sign-in** needs a real OAuth client id with `http://localhost:3000` as an authorised origin.
- **City search** (I-05.15, `GET /places`) needs a one-off GeoNames import (CC BY 4.0, credit "GeoNames"). Until then
  the search answers 503 `PLACES_NOT_IMPORTED` and the city picker says search isn't available (B-040). With the
  compose stack up, `make places` downloads `cities15000.zip` into `build/geonames/` and imports it (~34k cities, a few
  seconds); `ALT_NAMES=1 make places` also loads `alternateNamesV2.zip` (~400 MB) for display names in en/ru/es.
  Without compose: download from https://download.geonames.org/export/dump/ and run
  `backend/.venv/bin/python backend/scripts/import_places.py --cities cities15000.zip [--alternate-names alternateNamesV2.zip]`.
  The app never calls GeoNames itself.
- **Passkeys** (I-13.20) work on `http://localhost` (browsers treat it as secure): the relying party id is the host of
  `APP_BASE_URL` and the allowed origin is `APP_BASE_URL` itself. Serving the SPA on another port (e.g. the E2E SPA on
  :3100) needs `WEBAUTHN_ORIGINS=http://localhost:3000,http://localhost:3100`. Without a fingerprint reader, Chrome
  DevTools → More tools → WebAuthn adds a virtual authenticator.
- **Web Push** is not built: reminders arrive in the in-app inbox and by email (Mailpit).
- **Open bugs** (plans tracker): B-016 (the landing Contact map loads Google Maps without consent; blocked on the
  consent banner decision) and B-033 (some dialogs don't focus their main input).
- **Stripe billing, Sign in with Apple, Google Calendar two-way sync and the Capacitor apps** are external tasks:
  plans are assigned by role grants (`scripts.grant_role`) until billing ships.
