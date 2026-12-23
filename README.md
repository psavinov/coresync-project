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
| API | Python 3.12, Flask, gunicorn, pydantic, OpenAPI 3.1 at `/api/v1/openapi.json` | `backend/src` |
| Live notifications | separate gevent SSE service (`events_app.py`), Redis pub/sub fan-out | `backend/src/events` |
| Jobs | Dramatiq worker (with a local multilingual embeddings model) and a scheduler | `backend/src/jobs` |
| Data | MongoDB 7 (migrations in `backend/src/migrations`), Redis 7 | |
| Mail | SMTP (own Postfix + OpenDKIM image in `mail/`, or any relay), IMAP for bounces and the support mailbox | `backend/src/email_delivery` |
| Ops | Docker Compose, nginx edge (`proxy/`), Prometheus + Grafana (`monitoring/`), optional Umami + Metabase | `docker-compose.yml` |

## Quick start

```sh
docker compose up -d --build                     # mongo, redis, mailpit, migrate, api, events, worker, scheduler
                                                 # (+ stripe-sync, stripe-listen with STRIPE_SECRET_KEY in .env: docs/billing.md)
curl -s localhost:8000/health/ready
cd frontend/coresync && npm ci
REACT_APP_CORESYNC_SERVER=http://localhost:8000 REACT_APP_EVENTS_SERVER=http://localhost:8001 npm start   # :3000
```

Emails land in Mailpit (http://localhost:8025). Full guide, without-Docker setup and troubleshooting:
[docs/local-development.md](docs/local-development.md). Quality gate: `make check` (what CI runs).

## Documentation

| Topic | Docs |
|-------|------|
| Running locally, load tests, E2E | [local-development.md](docs/local-development.md), [performance-baseline.md](docs/performance-baseline.md) |
| Deploying: options, hosting and budgets | [deployment-options.md](docs/deployment-options.md) |
| Operations | [runbooks](docs/runbooks/README.md): deploy/rollback, backup/restore, secret rotation, job backlog, mass bounce, index failure, support |
| API | [openapi](docs/api/openapi.md), [versioning](docs/api/versioning.md), [error codes](docs/api/error-codes.md), [pagination](docs/api/pagination.md), [idempotency](docs/api/idempotency.md), [concurrency](docs/api/concurrency.md), [webhooks](docs/api/webhooks.md), [calendar feed](docs/api/calendar-feed.md), [import](docs/api/import.md), [mobile auth](docs/api/mobile-auth.md), [devices](docs/api/devices.md), [app config](docs/api/app-config.md), [CHANGELOG](backend/api-contract/CHANGELOG.md) |
| Security and privacy | [threat model](docs/security/threat-model.md), [ASVS L2](docs/security/asvs-l2.md), [RBAC](docs/security/rbac.md), [ZAP triage](docs/security/zap-triage.md), [retention](docs/privacy/retention.md), [retired fields](docs/privacy/retired-fields.md) |
| Analytics and flags | [KPI dashboard](docs/analytics/kpi-dashboard.md), [feature flags](docs/analytics/feature-flags.md), [experiments](docs/analytics/experiments.md), [self-hosted tools](docs/analytics/self-hosted.md) |
| AI coaching | [docs/ai/README.md](docs/ai/README.md) |
| Wording and translations | [glossary](docs/i18n/glossary.md), [frontend README](frontend/coresync/README.md#wording-and-translations) |
| Accessibility, PWA | [a11y release checklist](docs/a11y-release-checklist.md), [offline check-ins](docs/pwa-offline-check-ins.md) |
| Content | [suggestion catalogue](content/suggestions/README.md), [email templates](backend/email-templates/README.md), [migrations](backend/src/migrations/README.md) |

Commit rules: [CLAUDE.md](CLAUDE.md) (`[<task-id>] <summary>`, one line, ≤ 128 characters).
