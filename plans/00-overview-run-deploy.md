# 0. CoreSync: product overview, local setup, production deployment

*Prepared after the code-quality work in `plans/01`–`03` was finished.*

The plans in this folder:

| # | File | Topic |
|---|------|-------|
| 0 | `00-overview-run-deploy.md` | This file: what the app does, gaps, how to run it, how to deploy it, and the first code review (§6) |
| 1 | `01-localization.md` | Wording clean-up and i18n (EN default, RU, ES) |
| 2 | `02-report.md` | Report redesign, history and traceability |
| 3 | `03-suggestions-engine.md` | Localized suggestions for values, goals and actions |
| 4 | `04-ui-ux-accessibility.md` | Canvas/UX redesign and accessibility |
| 5 | `05-user-profile.md` | Profile fields for a social product |
| 6 | `06-social-interaction.md` | Matching, anonymous invites, contacts, chat, blocking |
| 7 | `07-rbac.md` | Roles, feature entitlements, admin API |
| 8 | `08-notifications-sse.md` | Real-time notifications over SSE (inbox, reminder scheduler, Redis fan-out) |
| 9 | `09-graphics-style.md` | Icons (SVG), typography, CSS architecture, Bootstrap, accessible on-brand colours |
| 10 | `10-billing-subscriptions.md` | Stripe subscriptions, EU VAT, webhooks → roles, pricing page |
| 11 | `11-email-push-delivery.md` | Transactional email, Web Push, digests, delivery router |
| 12 | `12-platform-operations.md` | Git, CI/CD, environments/IaC, migrations, background jobs, observability, backups/DR |
| 13 | `13-security-privacy-compliance.md` | GDPR programme, legal docs, CSP/headers, MFA, supply chain, pentest |
| 14 | `14-analytics-flags-feedback.md` | Product metrics, feature flags & experiments, in-app feedback & support |
| 15 | `15-api-mobile-integrations.md` | `/api/v1` + OpenAPI + pagination, mobile apps (PWA → Capacitor), calendar integrations |
| 16 | `16-ai-coach.md` | Optional Premium AI coaching (grounded suggestions, weekly summaries) |

### Third-party services policy (applies to all plans)

- **Default: in-house or self-hosted open-source.** Every capability is first planned with our own code, or with free open-source software we run ourselves (libraries such as i18next, Recharts, Lucide and Dramatiq, and self-hostable tools such as GlitchTip, Uptime Kuma, Metabase and ALTCHA).
- **Paid, free-tier or cloud services** (e.g. PostHog Cloud, Sentry SaaS, hosted email APIs, hosted LLMs, cloud TMS, RevenueCat, external pentests) appear in the plans only as **last-resort alternatives**. **There's no need to implement any of them without the author's explicit consent.**
- **Exceptions:** the deployment platform and its managed building blocks (§5 tables, kept as they are) and **Stripe** for payments (plan 10, which also lists alternatives for reference).
- **Free platform services** required by the platform itself are fine: browser Web Push services, Apple/Google push for native apps, Sign in with Google/Apple, and Google Calendar APIs for the calendar integration.
- Non-hosting add-ons mentioned in the §5 budgets (error tracking, email API) follow the in-house defaults of plans 11 and 12 unless the author approves the paid option.

### Roadmap (phases, dependencies, effort)

| Phase | Goal | Plans | ≈ Dev-days |
|-------|------|-------|-----------|
| **A. Foundation** | Safe to ship anything | 12 (repo, CI/CD, compose, IaC, migrations, jobs) · 13 (legal docs, CSP, MFA for staff) · 11 phase 1 (verification/reset emails) · 5 phase 2 (account essentials) · 14 phase 1 (events before beta) | ≈ 35 |
| **B. Private beta product** | People set up and follow through | 1 (i18n) · 9 + 4 (design system, themes, new UI, a11y) · 3 (suggestions + onboarding) · 2 (check-ins + report v2) · 8 + 11 (real-time + push/email reminders) | ≈ 115 |
| **C. Monetisation** | Validate willingness to pay | 7 (RBAC) · 10 (Stripe) · 14 (flags, experiments, dashboards) | ≈ 25 |
| **D. Social** | Accountability network | 5 (profile) · 6 (matching, invites, chat) · 13 (DPIA, DSA basics) | ≈ 45 |
| **E. Reach** | Stores and integrations | 15 (API v1 first, then mobile apps and calendar sync) · 16 (optional AI coach) | ≈ 30 (+ ≈ 20 mobile) |
| **Total** | | | **≈ 250 dev-days**, about 12 months for 1 developer or 6–7 months for 2, plus design, translation, content and legal work |

Notes: phase A items unblock everything else. Plan 15 phase 1 (`/api/v1`, pagination, OpenAPI) is cheapest done early, ideally together with phase B. Plan 16 is gated on real usage data from plans 2 and 3.

---

## 1. What the application does

CoreSync is a **values-first personal planning tool**. The tagline is "Become a better version of yourself". The one-pager pitches it as the answer to goal abandonment, with a free / $0.99 / $2.99 subscription model.

```
Value (e.g. "Family", importance 1–5, colour)
 └─ Goal (title, importance 1–5, optional deadline, achieved flag, can nest: child goals)
     ├─ Targets: minimum / "100%" / maximum   ← three levels of success
     └─ Actions (reminders) per target level: one-off or recurring (daily … yearly),
        optional "notify me", optional export to Google Calendar
```

Main user flows today:
1. **Landing page** (Home / About / Contact) with sign-up and login (email + password, Google; Facebook exists in the backend only).
2. **Canvas**: value cards on a grid → click a value → accordion of goals (with child goals) → per-target action lists in modals.
3. **Notifications bell**: actions due "today" in the user's timezone, which can be paused for today or stopped.
4. **Report**: an alignment score per value (|value importance − average goal importance|), values without goals, too many ongoing goals, low/high-priority imbalance, overdue goals, goals missing targets. Exportable to PDF.
5. **Settings**: name, email, date of birth, news opt-in, gender, age range, location ("Locate me").

## 2. What is good

- **The value-first model is a real differentiator.** Most goal apps start from goals or tasks. Anchoring goals to weighted values gives the app something to analyse ("am I investing in what I say matters?").
- **Three-level targets (minimum / expected / stretch)** are a strong, research-friendly idea: they reduce the all-or-nothing abandonment the one-pager talks about.
- **Simple scales** (importance 1–5) keep data entry light.
- **Recurring reminders + Google Calendar** connect planning with real life.
- **A report from day one**, even if basic, is the right instinct: it makes the product feel like a coach, not a list.
- **Engineering baseline is now solid**: validated API, per-user data isolation, rate limits, httpOnly cookie sessions, timezone-aware scheduling, ~350 BE and ~360 FE tests, CI, Vite build.

## 3. What is missing (functionality)

> **Update:** this list is from before the plans were carried out. All of these gaps are now closed, except that Community and
> paid plans are switched off for the beta. Facebook login was removed instead of finished. See [README.md](README.md).

Ordered by impact on the core promise ("people actually follow through"):

| # | Gap | Why it matters | Covered by |
|---|-----|----------------|-----------|
| 1 | **No progress tracking.** Actions can't be marked done or skipped, goals are only "achieved yes/no", and there are no check-ins or streaks. | The app can't measure follow-through, so the report can only judge the plan, never the execution. This is the biggest gap. | Plan 2 (`action_logs`), plan 4 ("Today" view) |
| 2 | **Reminders are never actually sent.** `notify` is stored, but there is no email/push worker; the bell only works while the app is open. | A reminder app that doesn't remind. | Plan 8 (scheduler + SSE), later Web Push/email |
| 3 | **No onboarding or suggestions.** Users face empty screens and must invent values, goals and actions. | Activation drop-off. | Plan 3, plan 4 |
| 4 | **No history.** The report is a snapshot that disappears. | Can't show progress, which is the main retention driver. | Plan 2 |
| 5 | **English only.** | The team and early market are ES/RU-speaking. | Plan 1 |
| 6 | **Weak on mobile.** Absolute-positioned cards, nested modals, hover-only icons. | Most self-improvement usage is on phones. | Plan 4 |
| 7 | **Account basics**: no email verification, password reset, password change, account deletion UI, or data export. | Trust, GDPR, support load. | Plan 5 (account tab) + small BE work |
| 8 | **No subscriptions or roles.** | The business model can't be enforced. | Plan 7 (+ Stripe later) |
| 9 | **No social layer.** | The pitch mentions like-minded people (the Settings copy already promises it). | Plans 5, 6 |
| 10 | **No reflection.** No weekly review, notes or journaling. | Reflection is what turns tracking into change. | Plan 2 (weekly review prompt) |
| 11 | **Product analytics / admin**: no metrics, no admin tools. | Can't validate the model (the one-pager's stated purpose of the Seed round). | Plans 14 (analytics, flags, feedback) and 7 (admin API) |
| 12 | Smaller items: Facebook login has no FE button; the Google sign-up flow still asks for a password; values/goals can't be archived (only deleted); actions can't move between targets. | Polish. | Plans 3, 4 |

---

## 4. Running the app locally

> **Update:** the maintained guide is [`docs/local-development.md`](../docs/local-development.md). Use it if the two differ.

### 4.0 Quick start with Docker (recommended)

Needs only Docker Desktop. From the repository root:

```bash
docker compose up -d --build   # api :8000, mongo :27017, redis :6379, mailpit :8025, catalogue seeded
curl localhost:8000/health/ready
cd frontend/coresync && npm ci && source Envs.sh && npm start   # SPA on :3000
```

- Ports already taken? `MONGO_PORT=27027 REDIS_PORT=6389 API_PORT=8010 docker compose up -d`.
- `docker compose --profile web up -d` also serves the production SPA image on :8080.
- `docker compose down` stops everything (data stays in named volumes; add `-v` to wipe).
- Emails sent by the API show up in Mailpit at http://localhost:8025.

The manual setup below is still supported.

### 4.1 Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.12 (`backend/.python-version`) | macOS: `brew install python@3.12` |
| Node.js | 20 LTS or newer (tested with 24) | `npm` comes with it |
| MongoDB | 7.x | Docker (recommended) or `brew install mongodb-community` |
| Docker | optional | Only to run MongoDB |

### 4.2 Infrastructure: MongoDB

```bash
# Option A: Docker (data persists in the named volume)
docker run -d --name coresync-mongo -p 27017:27017 -v coresync-mongo:/data/db mongo:7

# Option B: Homebrew
brew services start mongodb-community
```

Seed the value catalogue (otherwise the "Choose from catalog" list is empty):

```bash
mongoimport --uri mongodb://localhost:27017 --db noname_1 \
  --collection default_values --jsonArray --file default_values.json
```

Indexes (unique email, TTLs and so on) are created automatically on the API's first database access.

### 4.3 Backend (Flask API on :8000)

```bash
cd backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env      # if you don't already have a local .env
```

Minimum `backend/.env` for local development:

```dotenv
DEV_MODE=true                 # enables dev defaults: non-Secure cookie, captcha bypass if no secret
SECRET_KEY=<python -c "import secrets;print(secrets.token_urlsafe(48))">
RECAPTCHA_SECRET_KEY=         # empty in dev = captcha bypassed; set it to test the real flow
GOOGLE_CLIENT_ID=<your OAuth client ID>
MONGO_URI=mongodb://localhost:27017
DATABASE_NAME=noname_1
CORS_ORIGINS=http://localhost:3000
```

```bash
cd src && ../.venv/bin/python main.py     # http://127.0.0.1:8000/ping -> "pong"
# tests
cd .. && .venv/bin/pytest --cov --cov-config=.coveragerc && .venv/bin/ruff check .
```


### 4.4 Frontend (Vite dev server on :3000)

```bash
cd frontend/coresync
npm ci
source Envs.sh            # REACT_APP_CORESYNC_SERVER=http://localhost:8000, Google client id, reCAPTCHA site key
npm start                 # http://localhost:3000
# tests / lint / build
npm run test:coverage && npm run lint && npm run build
```

External consoles to configure once:
- **Google OAuth client**: add `http://localhost:3000` as an authorised JavaScript origin.
- **reCAPTCHA v2 site key**: add `localhost` to the allowed domains.

### 4.5 Smoke test

1. Open http://localhost:3000 → **Get Started** → sign up (password ≥ 8 characters).
2. **Keep Improving** → add a value from the catalogue → open goals → add a goal with targets.
3. As a Google sign-in user (or after plan 4's change, any user), add an action reminder for today, reload, and check the bell.
4. Open **My CoreSync Report**.

### 4.6 Troubleshooting

| Symptom | Cause / fix |
|---------|-------------|
| Logged out after every API restart | `SECRET_KEY` isn't set, so dev mode generates a temporary one. Put a fixed key in `.env`. |
| Browser console: CORS errors | The frontend origin isn't in `CORS_ORIGINS`, or the frontend isn't on port 3000. |
| Session lost on reload | The API and SPA must be same-site (`localhost` + `localhost` is fine). Don't mix `127.0.0.1` with `localhost`. |
| `Could not create index ... uniq_email` in the API log | Duplicate emails that differ only in case in old data. Merge or delete them, then restart. |
| Empty value catalogue | Run the `mongoimport` step in §4.2. |

---

## 5. Production deployment

> **Update:** newer options and prices are in [`docs/deployment-options.md`](../docs/deployment-options.md). The hosting decision
> (E-00.02) is still pending.

### 5.1 Target architecture

```
                 ┌────────────── coresync.me (CDN, static SPA build) ──────────────┐
 Browser ───────►│ CloudFront/Cloudflare + S3/R2 or Pages                           │
   │             └──────────────────────────────────────────────────────────────────┘
   │  HTTPS (same-site: api.coresync.me, httpOnly refresh cookie)
   └──────────► Load balancer / managed container platform
                   └─ API containers (gunicorn + Flask, ≥2 for HA)
                        ├─ Managed MongoDB (replica set, backups, PITR) – platform-native or Atlas
                        ├─ Redis (shared rate limits; later: queue, chat pub/sub)
                        ├─ Worker/scheduler container (reminder emails/push, weekly reports, matching jobs)
                        ├─ Email provider (SES/Postmark/Resend): verification, reset, reminders
                        └─ Object storage (avatars, report PDFs) – plans 2, 5
 Observability: Sentry (FE + BE errors), uptime checks, structured logs
 Secrets: the platform's secret store (DigitalOcean encrypted env / Azure Key Vault / AWS Secrets Manager / …)
```

### 5.2 Code prerequisites before the first production deploy

1. `Dockerfile` for the API (python:3.12-slim + `tzdata`; `gunicorn -w 2 -k gthread --threads 4 main:app`), plus `docker-compose.yml` (api + mongo) for parity.
2. Add `gunicorn` to `requirements.txt`, and a `/health` endpoint that pings Mongo.
3. **Shared rate-limit store** (Redis) once there's more than one worker; the current limiter is per process (BE-25 note).
4. Email verification and password reset (needed before public sign-ups; see plan 5).
5. Production env: `DEV_MODE=false`, rotated secrets, `CORS_ORIGINS=https://coresync.me`, `COOKIE_DOMAIN` if needed, `TRUST_PROXY=true` behind the load balancer, `DEFAULT_TIMEZONE=Europe/Madrid`.
6. Staging environment identical to production (smaller sizes), deployed from `master`; production from tags.
7. GitHub Actions: build and push the image, run migrations/seed scripts, deploy, smoke-test `/health`.
8. Backups: the managed database's continuous backup / PITR, plus a monthly restore drill.
9. Legal pages: privacy policy, terms and cookie notice (the refresh cookie is strictly necessary, so no banner is required for it; analytics would need consent).

### 5.3 What the platform must provide

Derived from the current code and plans 1–8:

| # | Capability | Needed for | Must-have at launch? |
|---|-----------|-----------|----------------------|
| R1 | Static hosting + CDN + TLS on a custom domain | SPA (`coresync.me`) | ✔ |
| R2 | Container hosting for the Flask API (≥ 2 instances, health checks, zero-downtime deploys) | API (`api.coresync.me`) | ✔ |
| R3 | **Long-lived HTTP connections** (SSE; idle timeout > 20 s heartbeat, no response buffering) | Notifications (plan 8), chat events (plan 6) | ✔ when plan 8 ships |
| R4 | Background worker (always-on process) | Reminder scheduler, matching, report snapshots | ✔ when plan 8 ships |
| R5 | Scheduled jobs (cron) | Weekly reports, retention/purge, digests | ✔ |
| R6 | **Managed MongoDB** (real MongoDB or highly compatible), backups / PITR, EU region | All data | ✔ |
| R7 | Managed Redis (or compatible) | Shared rate limits, SSE fan-out (pub/sub), queues | ✔ with > 1 API instance |
| R8 | Object storage (S3 API) | Avatars, PDF exports, backups | plan 5 |
| R9 | Transactional email | Verification, password reset, reminder emails, digests | ✔ (before public sign-up) |
| R10 | Secrets management | JWT/reCAPTCHA/Google/FB secrets | ✔ |
| R11 | Logs, metrics, alerts | Operations | ✔ (+ Sentry for errors, any platform) |
| R12 | EU data residency (GDPR, EU-based team) | Compliance | ✔ |
| R13 | Autoscaling | Growth stage | later |

### 5.4 Single-platform options: feature coverage

✔ = native managed service · ◐ = available with caveats / via the platform marketplace on the same bill · ✗ = needs an external provider

| Capability | **DigitalOcean** (App Platform) | **Microsoft Azure** | **AWS** | **Google Cloud** | **Render** | **Fly.io** |
|-----------|-------------------|-------|-----|-----|--------|--------|
| R1 Static SPA + CDN | ✔ static sites (free tier) | ✔ Static Web Apps | ✔ S3 + CloudFront | ✔ Firebase Hosting / Cloud CDN | ✔ static sites (free) | ◐ serve from a container + Fly edge |
| R2 Containers | ✔ App Platform services | ✔ Container Apps | ✔ ECS Fargate (App Runner: see R3) | ✔ Cloud Run | ✔ web services | ✔ Machines |
| R3 Long-lived SSE | ◐ supported; verify the max request duration, streams reconnect with `Last-Event-ID` | ✔ Container Apps (configurable timeouts) | ✔ Fargate + ALB (idle timeout up to 4000 s); ✗ App Runner (short request timeout) | ✔ Cloud Run (requests up to 60 min; needs min instances ≥ 1) | ✔ | ✔ |
| R4 Worker | ✔ workers | ✔ Container Apps (no ingress) | ✔ Fargate service | ◐ Cloud Run with min instances / always-on CPU | ✔ background workers | ✔ |
| R5 Cron | ✔ App Platform jobs | ✔ Container Apps jobs | ✔ EventBridge Scheduler + Fargate tasks | ✔ Cloud Scheduler + Cloud Run jobs | ✔ cron jobs | ◐ scheduled Machines |
| R6 MongoDB | ✔ **Managed MongoDB (genuine MongoDB)** | ◐ Cosmos DB for MongoDB **vCore** (wire-compatible; verify TTL/unique/regex behaviour) or Atlas via Azure Marketplace | ◐ Atlas via AWS Marketplace (billed by AWS) or DocumentDB (partial compatibility) | ◐ Atlas via GCP Marketplace | ✗ Atlas | ✗ Atlas |
| R7 Redis | ✔ Managed Valkey/Redis | ✔ Azure Cache for Redis | ✔ ElastiCache (Valkey) | ✔ Memorystore | ✔ Key Value (Redis-compatible) | ◐ Upstash (integrated) |
| R8 Object storage | ✔ Spaces (+ CDN) | ✔ Blob Storage | ✔ S3 | ✔ Cloud Storage | ✗ (use Cloudflare R2/S3) | ◐ Tigris (integrated) |
| R9 Email | ✗ (Postmark/Resend/SES) | ✔ **Communication Services Email** | ✔ SES | ✗ (SendGrid via marketplace) | ✗ | ✗ |
| R10 Secrets | ✔ encrypted env vars | ✔ Key Vault | ✔ Secrets Manager / SSM | ✔ Secret Manager | ✔ env groups / secret files | ✔ secrets |
| R11 Logs/metrics | ◐ built-in basic + log forwarding | ✔ Monitor / App Insights | ✔ CloudWatch | ✔ Cloud Logging/Monitoring | ◐ built-in basic + log streams | ◐ built-in + Grafana |
| R12 EU region | ✔ FRA1, AMS3, LON1 | ✔ (Spain Central, West Europe…) | ✔ (eu-south-2 Spain, eu-central-1…) | ✔ (europe-southwest1 Madrid…) | ✔ Frankfurt | ✔ (mad, fra, ams…) |
| R13 Autoscaling | ◐ (Pro containers) | ✔ | ✔ | ✔ | ◐ (higher plans) | ◐ (autostart/stop, manual scale) |
| **Covered natively** | **11 / 13** (all but email + full observability) | **13 / 13** (Mongo-compatible, not MongoDB) | **13 / 13** (Mongo via Atlas Marketplace) | **11 / 13** | **8 / 13** | **8 / 13** |
| Operational complexity | Low | Medium | High | Medium | Very low | Low–medium |

### 5.5 Approximate monthly budgets per platform and stage

Stages: **Beta** ≤ 1k users (1 API instance, no Redis needed yet) · **Launch** ≤ 10k MAU (2 API + 1 events/SSE + 1 worker, HA database, Redis) · **Growth** ~200k MAU (autoscaled API 4–8, events 2–4, larger HA DB).
**Rough list-price estimates in USD/month, late-2026 assumptions, excluding tax, credits and egress spikes.** Verify with each provider's calculator before committing.

| Platform (all-in on one bill unless noted) | Beta | Launch | Growth | Notes |
|---------------------------------------------|------|--------|--------|-------|
| **DigitalOcean** App Platform + Managed MongoDB + Managed Valkey + Spaces | **$40–60** | **$170–260** | $800–1,400 | Only email is external (+$0–20, Postmark/Resend). Beta: static free, API $12, worker $5–12, MongoDB single node ~$15, Spaces $5. Launch: 2× API $25, events $12–25, worker $12, MongoDB 3-node HA ~$60–100, Valkey $15–30 |
| **Azure** Static Web Apps + Container Apps + Cosmos DB for MongoDB vCore + Cache for Redis + ACS Email | $20–70 (vCore free tier, Container Apps free grant) | $230–380 | $1,000–1,900 | Truly single vendor including email. Cosmos vCore HA ~$150–250 at launch; Redis Basic C0 ~$16 (Standard ~$40) |
| **AWS** S3+CloudFront + ECS Fargate + ALB + Atlas (AWS Marketplace) + ElastiCache + SES | $70–130 | $280–450 | $1,100–2,000 | Hidden fixed costs: ALB ~$18–25, NAT Gateway ~$35+ (avoid with public subnets / VPC endpoints). Atlas M10 ~$57, M30 ~$390. Most mature, most ops work |
| **Google Cloud** Firebase Hosting + Cloud Run + Atlas (GCP Marketplace) + Memorystore + SendGrid | $30–80 | $230–380 | $1,000–1,800 | Cloud Run scales to zero for the API; the SSE/events service needs min instances ≥ 1. Memorystore Basic 1 GB ~$35 |
| **Render** static + web services + worker + cron + Key Value; Atlas external; R2 for storage | $25–60 | $170–300 | $900–1,600 | Simplest DX; two extra vendors (Atlas, storage) plus email |
| **Fly.io** Machines + Upstash + Tigris; Atlas external | $15–50 | $150–280 | $800–1,500 | Cheapest beta; more DIY (static hosting, cron, observability) |
| *Reference:* 2024 AWS estimate (EC2 ×3 + ALB + S3 + CloudFront + DocumentDB) | — | $274 | — | Inflated by an assumed 100 M CDN/S3 requests (~$150) and no autoscaling (see below) |

Add on any platform: **Sentry** (free → $26/mo Team), **domain/DNS** (~$1–2/mo; Cloudflare DNS free), **transactional email** if not native ($0–20 at launch, $50–100 at growth).

**Startup credits** (verify current programmes before choosing): AWS Activate, Google for Startups Cloud, Microsoft for Startups (Founders Hub) and DigitalOcean Hatch all offer credits, from a few thousand to six figures for funded startups. With the planned Seed round, credits can cover the first 12–24 months on AWS, GCP or Azure, which can outweigh the list-price differences above.

**Notes on the 2024 AWS estimate** (`docs/CoreSync Infra - AWS Pricing Calculator.pdf`):
- It assumed **100 M CDN/S3 requests a month** ($150 of the total). That's far above beta/launch traffic, so expect ~$5–20.
- **3 × always-on t3.small EC2 instances with no autoscaling** is over-provisioned for launch and under-resilient (no managed deploys). Managed containers are simpler.
- **DocumentDB** isn't fully MongoDB-compatible (some `$regex`/index behaviours differ), and it costs as much as Atlas M10 without Atlas tooling. If AWS is chosen, use **Atlas through the AWS Marketplace** (same bill, runs in AWS) in an EU region.

### 5.6 Recommendation

1. **Best single-platform fit: DigitalOcean App Platform** (region FRA1 or AMS3). It's the only option where the app hosting, workers, cron, **genuine managed MongoDB**, Redis-compatible cache and S3-compatible storage all come from one provider with simple, predictable pricing (~$50 beta, ~$200 launch). Only transactional email is added (Postmark or Resend). One person can run it, and the Docker image and MongoDB stay portable.
   - Before committing, run a quick spike to confirm SSE behaviour (max request duration, no buffering) with the plan 8 heartbeat and reconnect logic.
2. **If strictly one vendor including email, or Microsoft credits are available: Azure** (Spain Central / West Europe) with Container Apps and Cosmos DB for MongoDB vCore. Run the backend test suite and the e2e flow against vCore first (TTL, unique and case-insensitive regex lookups, `find_one_and_update` upserts).
3. **If investors require AWS, or there are large AWS Activate credits:** ECS Fargate + ALB + Atlas via AWS Marketplace + ElastiCache + SES in eu-south-2 (Spain) or eu-central-1. Budget extra for ALB/NAT, and accept the higher ops effort (consider AWS Copilot or Terraform modules).
4. **Avoid at launch:** App Runner (SSE limits), DocumentDB (compatibility), and self-managed MongoDB containers without automated backups.

Whatever the platform: staging plus production environments, infrastructure as code (DigitalOcean App Spec / Bicep / Terraform), automated database backups with a monthly restore drill, Sentry, uptime checks on `/health`, and budget alerts at 80 % of the expected spend.

---

## 6. MVP code review

The first code review of the MVP, before the plans above. It covers `backend/src` (Flask + MongoDB API) and `frontend/coresync` (React SPA). It is kept as a record: the fix status and test counts are from that time. The current status of each issue is in the two review plans below; only hosting (BE-27) and the lawyer's review (BE-28) are left.

| File | Contents |
|------|----------|
| `01-backend-improvement-plan.md` | 21 coding issues (BE-01…BE-21) and 8 non-coding issues (BE-22…BE-29), a phased roadmap, and the test suite |
| `03-cookie-session-plan.md` | Moving the login token out of browser storage: httpOnly refresh cookie plus in-memory access token (implemented) |
| `02-frontend-improvement-plan.md` | 16 coding issues (FE-01…FE-16) and 6 non-coding issues (FE-17…FE-22), a phased roadmap, and the test suite |

### 6.1 Top 10, in fix order

> **Frontend: every coding issue (FE-01…FE-16) is fixed.** Also done: the Vite/Vitest migration and moment→date-fns (FE-15, FE-19), plus httpOnly cookie sessions (plans/03). Remaining FE work: CSP, i18n, UX polish and deployment (FE-17, 18, 20–22).
>
> **Backend: every coding issue (BE-01…BE-21) and the security/ops items BE-22, 23 and 25 are fixed.** Still open: BE-24 (`git init`) and BE-26 to 29 (platform work).

1. **BE-22 / FE-17: configuration in code and an open debugger.** `debug=True` on `0.0.0.0` exposes the Werkzeug debugger (remote code execution). Move config to the environment.
2. **BE-01: every empty list response is corrupted** (`"[]"` is treated as a `(body, status)` tuple). Every new user hits this on first load.
3. **BE-02: `python main.py` starts an app with only `/ping`**, because of circular imports.
4. **BE-15: account pre-hijacking and Facebook token substitution.** Fix email verification, server-side `source`, the FB `debug_token` check, and case-insensitive unique emails.
5. **BE-05 + FE-04: marking a goal achieved wipes its deadline**, and any partial PATCH un-achieves goals.
6. **BE-07: the report crashes** for goals created without min/mid/max.
7. **BE-08: missing ids return 500, and user deletion fails after deleting the user's data.**
8. **FE-01 / FE-02: reminders are saved an hour late, and "Bi-weekly" is saved as "daily"** (three different spellings of the rule across FE and BE).
9. **FE-07: the API layer ignores HTTP status and never shows server error messages.**
10. **FE-08: session timing is inconsistent (5 min vs 45 min), the refresh is lost on reload, and the Google ID token is logged to the console.**

### 6.2 Test suites

| | Tooling | Result | Coverage |
|-|---------|--------|----------|
| Backend | pytest, mongomock, freezegun, ruff | 328 passed, 0 known-bug guards left | 99.5% lines |
| Frontend | Vitest 2 + jsdom, React Testing Library, ESLint | 362 passed, 0 known-bug guards left | 99% lines / 95% branches |

**Known-bug convention.** Tests describe the *correct* behaviour. Tests for open bugs are tagged with the plan ID: `@known_bug("BE-xx")` (strict xfail) or `knownBug('FE-xx')`. They pass while the bug exists and **fail once it is fixed**, which is the reminder to remove the tag. That keeps the plans and the code from drifting apart.

```bash
# backend
cd backend && python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest --cov --cov-config=.coveragerc

# frontend
cd frontend/coresync && npm ci && npm run test:coverage   # Vitest
```

### 6.3 Changes made to the project (tests and tooling only, no app code changed)
- `backend/requirements.txt`, `requirements-dev.txt`, `pytest.ini`, `.coveragerc`, `backend/test/*`, `backend/.venv/` (local virtualenv)
- `frontend/coresync/package.json`: added `test:ci` and `test:coverage` scripts and a `jest` block (transform the ESM `@uidotdev/usehooks`, coverage scope)
- `frontend/coresync/src/setupTests.js` (mocks and env), `src/test-utils/`, `src/__tests__/*`
- Removed the CRA boilerplate `src/App.test.js` (it looked for "learn react" and always failed)

### 6.4 Recommended next steps
- `git init` before any fixes (the folder is not under version control) and add CI that runs both suites (BE-24, FE-15).
- Work through each plan's Phase 0 → Phase 1. Each fix already has tests: when it lands, its known-bug tests fail until you remove the tag.
