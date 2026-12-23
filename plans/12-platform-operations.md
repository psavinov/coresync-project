# 12. Platform & operations plan: repo, CI/CD, environments, migrations, background jobs, observability, DR

**Status:** local part implemented; repository and CI started; hosting, delivery and production monitoring are pending · [tracker](Decomposition-internal/PROGRESS.md) · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why it's needed:** almost every plan adds a worker job (weekly reports, matching, reminders, digests, billing reconciliation, retention) or a data migration (renamed collections, backfills), and they all assume CI/CD, staging, monitoring and backups. Open items from the original review (BE-24 git/CI, BE-26 observability, BE-27 deployment) also land here. This is the foundation that makes the other plans safe to ship.

## 12.1 Repository & workflow
- **`git init` now**, push to a private repository: GitHub, or a **self-hosted Forgejo/Gitea** if everything should stay in-house (code hosting and CI are treated as part of the deployment toolchain). Monorepo: `backend/`, `frontend/coresync/`, `infra/`, `content/`, `plans/`). Delete committed junk (`.DS_Store`, `docs/.~lock*`, stale `backend/src/frontend` build) and add root `.gitignore` / `.gitattributes`.
- **Secret scanning before the first push** (`gitleaks`). The old secrets that lived in `config.json` must not enter history (they're already rotated per plan 0).
- Trunk-based development with short-lived branches; PRs need green CI plus one review; Conventional Commits → automatic changelog; release tags `vYYYY.MM.N`.
- `CODEOWNERS`, PR template (checklist: tests, i18n keys, a11y, migration, docs), Dependabot or Renovate (weekly, grouped).

## 12.2 CI/CD (GitHub Actions, extending the existing `ci.yml`; Forgejo Actions / Woodpecker CI if self-hosted)

| Stage | Backend | Frontend |
|-------|---------|----------|
| Lint | ruff, (later) mypy | eslint, stylelint (plan 9), i18n key parity (plan 1) |
| Test | pytest + coverage ≥ 95 % | vitest + coverage thresholds |
| Security | `pip-audit`, Bandit, gitleaks | `npm audit --omit=dev`, gitleaks |
| Build | Docker image (multi-stage, non-root, `python:3.12-slim` + `tzdata`), SBOM (syft), image scan (Trivy) | `vite build`, bundle-size budget check |
| E2E | **docker-compose stack** (api, worker, mongo, redis, mailpit) + Playwright suite (auth, values→goals→actions, report, notifications, theme/locale) | |
| Deploy | master → **staging** automatically; tag → **production** with manual approval; run migrations as a one-off job before the new version takes traffic; smoke test `/health`; automatic rollback on failure | static upload + CDN invalidation |

Preview environments per PR (frontend only, e.g. Cloudflare Pages / DigitalOcean static) pointing at staging.

## 12.3 Environments & configuration
- **local** (docker-compose: mongo, redis, mailpit, stripe-cli optional) · **staging** (production-like, smaller sizes, anonymised seed data, Stripe test mode) · **production**.
- **Infrastructure as code** for the chosen platform (plan 0 §5: DigitalOcean App Spec / Bicep / Terraform) in `infra/`, reviewed like code; no manual console changes.
- Config through environment variables only (already the case); secrets in the platform secret store; `.env.example` stays the documentation; config validation at startup already exists (BE-22).

## 12.4 Database migrations framework
Several plans change data (rename `notifications` → `reminder_skips`, `default_values` → `value_templates`, `template_key` backfill, the `profiles` split, `theme`/`language` fields). Today there's no mechanism.
- `backend/migrations/NNNN_description.py` with `up(db)` (and optional `down(db)`). A runner (`python -m migrations upgrade`) records applied versions in a `schema_migrations` collection and takes a **distributed lock** (a document with a TTL) so only one instance migrates.
- Rules: **expand → migrate → contract** (add the new field or collection, deploy code that writes both, backfill in batches, then remove the old one in a later release). Migrations are idempotent and batch through large collections with progress logs. Each has a test against a fixture DB.
- Index management moves from `ensure_indexes()` at runtime into migrations (runtime keeps a verify-only check).

## 12.5 Background jobs framework
Needed by plans 2 (weekly reports), 3 (popularity), 6 (matching), 8 (reminder scheduler), 10 (webhook processing, reconciliation), 11 (deliveries, digests) and 13 (retention, deletion).
- **Dramatiq or RQ on Redis** (simple, Python-native) for queued jobs, plus **APScheduler or a cron-style scheduler** in the worker process for periodic jobs. (Celery works too, but it's heavier than needed.)
- Conventions: every job is **idempotent** (keyed by a natural id), has a timeout, retries with exponential backoff and a dead-letter queue, emits a metric, and logs a correlation id. Periodic jobs take a lock so only one instance runs them.
- Per-user time-based jobs (weekly report at 18:00 local) use a `next_run_at` index pattern (like plan 8's reminder schedule), not one cron entry per user.
- Admin endpoints (plan 7) to view queue depth, failed jobs and retry/discard.

## 12.6 Observability
- **Structured JSON logs** (`structlog` or the stdlib JSON formatter) with request id (`X-Request-ID`, generated if missing, returned in responses and shown in error toasts as "Error ID"), user id hash, route and latency. **No PII or secrets in logs** (redaction filter for emails, tokens and passwords).
- **Errors (in-house, default):** a minimal pipeline of backend exceptions logged with request ids into an `error_events` collection (grouped by fingerprint, TTL 90 days), plus a `POST /api/v1/client-errors` endpoint for frontend errors (rate-limited, source-mapped on the server from build artifacts), with an admin view and an email alert on new fingerprints. If more is needed: self-hosted **GlitchTip** (open source, Sentry-SDK-compatible, a small container + Postgres). Sentry SaaS is a last resort with the author's consent; the SDK works with both, so switching is configuration only.
- **Metrics:** RED metrics per endpoint (rate, errors, duration), job durations and failures, SSE open streams and delivery latency (plan 8), email/push delivery outcomes (plan 11), DB slow queries (Atlas or managed Mongo profiler). Use the platform's native monitoring, or self-hosted **Prometheus + Grafana** (open source; `prometheus-flask-exporter`, OpenTelemetry SDK for traces later). Grafana Cloud or other SaaS monitoring only as a last resort with the author's consent.
- **Health:** `/health/live` (process up) and `/health/ready` (Mongo and Redis reachable, migrations applied).
- **SLOs and alerts:** API availability 99.5 % monthly, p95 latency < 300 ms for CRUD, reminder delivery within 60 s of due time, error budget alerts; uptime checks from outside (self-hosted **Uptime Kuma** on a separate small host, or a probe job in a second region; SaaS monitors only with consent); alerts to email and phone (on-call rota of the 2 founders, documented escalation).
- **Runbooks** in `infra/runbooks/`: deploy and rollback, restore from backup, rotate secrets, Stripe webhook backlog, mass email bounce, Mongo index failure.

## 12.7 Backups & disaster recovery
- Managed DB continuous backup / PITR (7–35 days by tier) + weekly logical export (`mongodump`) to object storage in another region, encrypted, retention 90 days.
- **Targets:** RPO ≤ 15 min, RTO ≤ 4 h for launch.
- **Quarterly restore drill** into staging (documented, timed).
- GDPR: deleted users vanish from backups as backups expire (stated in the privacy policy); a "deletion ledger" re-applies deletions if a restore happens.

## 12.8 Performance & capacity
- Load tests (k6) per release candidate for the key flows (login/refresh, canvas load, report generation, SSE fan-out), with budgets: p95 < 300 ms at 200 RPS on launch sizing.
- Review queries and indexes for list endpoints (add **pagination** to all list endpoints before users have hundreds of items; see plan 15 API standards).
- Frontend: Lighthouse CI on key routes (performance ≥ 90 mobile), bundle budget (plan 9).

## 12.9 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Git repo + hygiene + secret scan + branch protection + Renovate | 0.5 d |
| 2 | Dockerfiles, docker-compose dev stack (mongo, redis, mailpit), gunicorn, health endpoints | 2 d |
| 3 | CI: security scans, image build/scan, E2E stack + first Playwright flows; CD to staging/prod with approvals, rollback | 3 d |
| 4 | IaC for the chosen platform (staging + prod), secrets, domains, TLS | 2 d |
| 5 | Migrations framework (+ move indexes) | 2 d |
| 6 | Jobs framework (queue + scheduler + conventions + admin view) | 3 d |
| 7 | Observability: JSON logs + request ids + redaction, in-house error tracking (BE/FE/worker) or self-hosted GlitchTip, metrics, Uptime Kuma, alerts, runbooks | 4 d |
| 8 | Backups, off-site dumps, first restore drill; load-test baseline | 2 d |
| **Total** | | **≈ 18–19 dev-days** |

**Do phases 1–5 first.** They're prerequisites for shipping plans 1–10 safely.
