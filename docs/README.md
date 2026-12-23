# CoreSync documentation

How CoreSync works **as built**, and how to run it. For why something was built and what comes next, see
[`plans/`](../plans/README.md).

## The idea

Most goal apps start from tasks. CoreSync starts from what matters to the person:

**values** (weighted 1–5) → **goals** with three target levels (minimum / target / stretch) → **actions** with
reminders and daily check-ins → a **report** that compares the effort put into each value with how much it matters.

The three levels are there so that a bad week still counts as progress, and the report shows whether effort goes where
the person says it should. Everything else (suggestions, notifications, AI coach, community) supports that loop.

A few principles explain many of the choices in these docs:

- **In-house or self-hosted first.** Paid or cloud services are used only when the owner agrees; Stripe is the main exception.
- **Private by default.** Values and goals can reveal health, beliefs or family life, so they are treated as sensitive data.
- **Docs live next to the code.** Metrics, alerts and dashboards are code in git, and the API spec is generated from the code.

## Start here

| I want to… | Read |
|------------|------|
| Run the app on my machine | [local-development.md](local-development.md) |
| Change the look or the wording | [design-system.md](design-system.md), [i18n/glossary.md](i18n/glossary.md) |
| Call the API | [api/openapi.md](api/openapi.md), then [api/versioning.md](api/versioning.md) and [api/error-codes.md](api/error-codes.md) |
| Choose where to host it | [deployment-options.md](deployment-options.md) |
| Deploy to one server | [runbooks/production-host.md](runbooks/production-host.md) |
| Fix something that is broken in production | [runbooks/README.md](runbooks/README.md) |
| Take payments with my own Stripe account | [stripe-setup.md](stripe-setup.md) |
| Run the private beta | [beta.md](beta.md) |

## What is where

### General

| File | Contents |
|------|----------|
| [local-development.md](local-development.md) | Running and testing the whole app, with Docker or without |
| [deployment-options.md](deployment-options.md) | Six production designs (A–F) with their components, trade-offs and monthly cost |
| [beta.md](beta.md) | Private beta: what testers get, invite waves, support, when Community comes back |
| [billing.md](billing.md) | Stripe subscriptions, VAT, refunds and disputes, testing in the sandbox |
| [stripe-setup.md](stripe-setup.md) | **Set up your own Stripe account**: keys, products, webhook, tax, going live |
| [legal-entity.md](legal-entity.md) | The config that says who runs CoreSync; **placeholders, replace before going live** |
| [design-system.md](design-system.md) | Colours, type, components and writing rules |
| [a11y-release-checklist.md](a11y-release-checklist.md) | Accessibility checks before a release that changes the UI |
| [performance-baseline.md](performance-baseline.md) | Load-test results and how to repeat them |
| [pwa-offline-check-ins.md](pwa-offline-check-ins.md) | How check-ins work without a connection |
| [values_examples.json](values_examples.json) | Sample list of values |

### Folders

| Folder | Contents |
|--------|----------|
| [ai/](ai/README.md) | The AI coach backend: pipeline, rules engine, safety, quotas, evaluation |
| [`analytics/`](analytics/README.md) | [Feature flags](analytics/feature-flags.md), [admin KPI dashboard](analytics/kpi-dashboard.md), [optional Umami and Metabase](analytics/self-hosted.md) |
| [`api/`](api/README.md) | [Postman collection](api/postman/README.md). Conventions: [spec](api/openapi.md), [versioning](api/versioning.md), [pagination](api/pagination.md), [ETags](api/concurrency.md), [idempotency](api/idempotency.md), [error codes](api/error-codes.md). Features: [app config](api/app-config.md), [calendar feed](api/calendar-feed.md), [devices](api/devices.md), [import](api/import.md), [native sign-in](api/mobile-auth.md), [webhooks](api/webhooks.md) |
| [`i18n/`](i18n/README.md) | [Glossary and tone guide](i18n/glossary.md) (EN, RU, ES), [English string inventory](i18n/en-inventory.md) |
| [observability/](observability/README.md) | Metrics, [alerts](observability/alerts.md), [dashboards](observability/dashboards.md) with screenshots, Grafana and Prometheus in production, [adding a metric](observability/adding-a-metric.md) |
| [`privacy/`](privacy/README.md) | [Retention schedule](privacy/retention.md), [business metrics and their privacy design](privacy/business-metrics.md), [retired profile fields](privacy/retired-fields.md) |
| [runbooks/](runbooks/README.md) | Step-by-step operations: deploy and roll back, backups, secrets, incidents, one page per type of alert |
| [`security/`](security/README.md) | [Threat model](security/threat-model.md), [OWASP ASVS L2 self-assessment](security/asvs-l2.md), [roles and entitlements](security/rbac.md), [dependency updates](security/dependency-updates.md), [ZAP scan triage](security/zap-triage.md) |

## Reading notes

- IDs such as `I-12.14`, `BR-19` or `SF-032` point to tasks in [`plans/`](../plans/README.md#ids).
- This is a cleaned copy. Dates and personal details are removed, details of open security items are marked
  "withheld", and **‹fill: …›** marks values the operator must supply.
- Docs close to the code live there: [frontend](../frontend/coresync/README.md),
  [migrations](../backend/src/migrations/README.md), [email templates](../backend/email-templates/README.md),
  [suggestion catalogue](../content/suggestions/README.md), [API changelog](../backend/api-contract/CHANGELOG.md).
