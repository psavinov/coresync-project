# Backend source

A Flask application built by a factory. The same code runs as several processes:

| Process | Start | Entry point |
|---------|-------|-------------|
| API | `gunicorn main:app` | [`main.py`](main.py), [`app_factory.py`](app_factory.py) |
| Live notifications | `gunicorn -k gevent … events_app:app` | [`events_app.py`](events_app.py) |
| Worker | `dramatiq jobs.registry` | [`jobs/registry.py`](jobs/registry.py) |
| Scheduler | `python -m jobs.scheduler` | [`jobs/scheduler.py`](jobs/scheduler.py) |
| Business metrics | `python -m metrics_exporter` | [`metrics_exporter/__main__.py`](metrics_exporter/__main__.py) |
| Migrations | `python -m migrations upgrade` | [`migrations/runner.py`](migrations/runner.py) |

Settings: [`config.py`](config.py). Defaults are in [`config.json`](config.json); secrets come only from the environment, and the app refuses to start
outside dev mode with a missing or local-only secret.

## Packages

**Planning and report**

| Package | Contents |
|---------|----------|
| [`controller/`](controller/README.md) | Endpoints for values, goals, actions, check-ins, report, profile, health |
| [`report/`](report/README.md) | The report engine, snapshots, recap and what-if |
| [`suggestions/`](suggestions/README.md) | The suggestion catalogue and its ranking |
| [`ai/`](ai/README.md) | The AI coach |
| [`data_import/`](data_import/README.md) | Import from CSV and JSON |
| [`places/`](places/README.md) | City autocomplete |

**Accounts and access**

| Package | Contents |
|---------|----------|
| [`auth/`](auth/README.md) | Sign-in, sessions, two-step verification, passkeys, consents |
| [`rbac/`](rbac/README.md) | Roles, plans, limits and the audit log |
| [`flags/`](flags/README.md) | Feature flags |
| [`billing/`](billing/README.md) | Stripe subscriptions |
| [`support/`](support/README.md) | Support tickets and staff account tools |

**Reaching people**

| Package | Contents |
|---------|----------|
| [`notifications/`](notifications/README.md) | The inbox, preferences and the delivery router |
| [`events/`](events/README.md) | The live stream (SSE) |
| [`email_delivery/`](email_delivery/README.md) | Outgoing mail, bounces, unsubscribe |
| [`web_push/`](web_push/README.md) | Browser notifications |
| [`devices/`](devices/README.md) | Registered browsers and phones |
| [`webhooks/`](webhooks/README.md) | Outgoing webhooks |
| [`calendar_feed/`](calendar_feed/README.md) | The private calendar subscription |
| [`social/`](social/README.md) | Community: matching, invites, chat, moderation |

**Foundations**

| Package | Contents |
|---------|----------|
| [`db/`](db/README.md) | MongoDB connection, models and indexes |
| [`migrations/`](migrations/README.md) | Database migrations |
| [`jobs/`](jobs/README.md) | Background jobs and the schedule |
| [`storage/`](storage/README.md) | File storage and avatars |
| [`analytics/`](analytics/README.md) | Product analytics |
| [`metrics/`](metrics/README.md), [`metrics_exporter/`](metrics_exporter/README.md) | Prometheus metrics |
| [`api_docs/`](api_docs/README.md), [`app_config/`](app_config/README.md) | The OpenAPI spec and the settings for native apps |
| [`decorator/`](decorator/README.md) | Decorators used by every endpoint |
| [`util/`](util/README.md) | Shared helpers |
| [`data/`](data/README.md) | Word and domain lists |
| [`scripts/`](scripts/README.md) | Commands for operators |

## Conventions

- Controllers expose a Flask `Blueprint` and never import the app object. [`app_factory.py`](app_factory.py) registers them.
- Every route is served under `/api/v1`. Errors have one JSON form with a stable code: [error codes](../../docs/api/error-codes.md).
- Times are stored in UTC; dates of actions are the user's local dates ([`util/time_util.py`](util/time_util.py)).
- A new collection that holds user data must be added to [`util/account_deletion.py`](util/account_deletion.py); a test fails otherwise.
