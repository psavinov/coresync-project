# CoreSync

A values-first personal planning app: **values** (weighted 1–5) → **goals** with three target levels (minimum /
target / stretch) → **actions** with reminders and daily check-ins. A report and its weekly history compare how much
effort goes into each value with how much it matters to the user. Also included: suggestions and onboarding, live
notifications, email reminders and digests, an accountability community (matching, invites, chat), plans and roles,
a public API with webhooks and a calendar feed, an offline-capable PWA, and optional AI coaching. English (default),
Russian, Spanish.

| Part | Stack | Where |
|------|-------|-------|
| SPA | React 18, Vite, react-i18next, Bootstrap 5 (Sass), Vitest, Playwright | [`frontend/coresync`](frontend/coresync/README.md) |
| API | Python 3.13, Flask, gunicorn, pydantic, OpenAPI 3.1 at `/api/v1/openapi.json` | [`backend/src`](backend/src/README.md) |
| Live notifications | separate gevent SSE service (`events_app.py`), Redis pub/sub fan-out | [`backend/src/events`](backend/src/events/README.md) |
| Jobs | Dramatiq worker (with a local multilingual embeddings model) and a scheduler | [`backend/src/jobs`](backend/src/jobs/README.md) |
| Data | MongoDB 9 (migrations in [`backend/src/migrations`](backend/src/migrations/README.md)), Redis 8 | |
| Mail | SMTP (own Postfix + OpenDKIM image in [`mail/`](mail/README.md), or any relay), IMAP for bounces and the support mailbox | [`backend/src/email_delivery`](backend/src/email_delivery/README.md) |
| Ops | Docker Compose, nginx edge ([`proxy/`](proxy/README.md)), Prometheus + Grafana ([`monitoring/`](monitoring/README.md)), optional Umami + Metabase | `docker-compose.yml` |

Other folders: [`backend/`](backend/README.md) (overview), [`content/`](content/README.md) (suggestion catalogue and quotes),
[`scripts/`](scripts/README.md) (backups, scans, load tests), [`testplans/`](testplans/README.md) (manual test plans and their specs),
[`analytics/`](analytics/README.md) (database access for Metabase).

## Quick start

```sh
docker compose up -d --build                     # mongo, redis, mailpit, migrate, api, events, worker, scheduler
                                                 # (+ stripe-sync, stripe-listen with STRIPE_SECRET_KEY in .env)
curl -s localhost:8000/health/ready
cd frontend/coresync && npm ci
REACT_APP_CORESYNC_SERVER=http://localhost:8000 REACT_APP_EVENTS_SERVER=http://localhost:8001 npm start   # :3000
```

Emails land in Mailpit (http://localhost:8025). Quality gate: `make check` (what CI runs).

### Test users

Ready-made local accounts with a verified email, values, goals, actions and six weeks of check-ins. With the stack
running, from the repository root:

```sh
make install                                     # once: creates backend/.venv (needs Python 3.13)
backend/.venv/bin/python testplans/test-users/create_test_users.py -n 5
```

Log in as `tester1@example.com` … `tester5@example.com` with the password `123456`. Add `--plan free` for Free accounts
(the default is Premium) or `--empty` to start at the setup wizard; `--delete` removes all of them. It only works on a
MongoDB on your machine. All options: [test users](testplans/test-users/README.md).

## Google sign-in

Off until you set it up: the repository contains no client ID, and without one the buttons are hidden and the API
refuses Google credentials.

1. In the [Google Cloud console](https://console.cloud.google.com/apis/credentials), configure the OAuth consent
   screen, then create an **OAuth client ID** of type *Web application*.
2. Add every address the SPA is served from to **Authorized JavaScript origins**, e.g. `http://localhost`,
   `http://localhost:3000`, `http://localhost:8080` and the production `https://` origin. No client secret is needed.
3. Set the same ID for the API and the SPA:
   - Docker Compose: `GOOGLE_CLIENT_ID=<id>` in the root `.env`, then `docker compose --profile web up -d --build` (the SPA
     gets it at build time).
   - Without Docker: `GOOGLE_CLIENT_ID=<id>` in `backend/.env`, and `REACT_APP_GOOGLE_CLIENT_ID=<id>` in the
     environment of `npm start` / `npm run build`.

## Documentation

| Topic | Docs |
|-------|------|
| How it works and how to run it | [docs](docs/README.md) |
| What was planned, done and pending | [plans](plans/README.md) |
| API changes | [CHANGELOG](backend/api-contract/CHANGELOG.md) |
| Frontend, wording and translations | [frontend README](frontend/coresync/README.md) |
| Content | [suggestion catalogue](content/suggestions/README.md), [email templates](backend/email-templates/README.md), [migrations](backend/src/migrations/README.md) |

Commit rules: `[<task-id>] <summary>`, one line, ≤ 128 characters.

## License

[MIT with commercial attribution](LICENSE): free to use, change and share. **Commercial use, including hosting it as a
service, requires a visible credit:** "Based on CoreSync by Pavel Savinov (pavel.savinov@coresync.me)". Third-party libraries, data and photos keep
their own licenses: [shipped libraries](frontend/coresync/public/third-party-notices.txt), [photos](frontend/coresync/docs/licences/images.md).
