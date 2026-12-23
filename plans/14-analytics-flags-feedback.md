# 14. Product analytics, feature flags, experiments & user feedback plan

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md) · the experiments module was later removed (I-14.18)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why it's needed:** the one-pager says the Seed round is for "model validation", and every plan defines success metrics (activation, follow-through, invite acceptance, conversion). There's no way to measure any of them today, no safe way to roll features out gradually, and no in-app channel for user feedback.

## 14.1 North-star & core metrics

| Level | Metric | Definition |
|-------|--------|-----------|
| **North star** | **Weekly follow-through users** | Users who completed ≥ 1 planned action in the week (needs plan 2 check-ins) |
| Activation | Activated in 24 h | Sign-up → ≥ 3 values, ≥ 1 goal with targets, ≥ 1 action within 24 h (plan 3/4 onboarding target) |
| Engagement | WAU/MAU, check-ins per active user per week, report views per week | |
| Retention | D1 / D7 / D30 cohorts, 8-week retention by acquisition channel | |
| Outcome | Average follow-through %, goals achieved per user per quarter | The product's promise |
| Social (plan 6) | Opt-in rate, invite acceptance, retention with vs. without accountability contact | Key hypothesis |
| Revenue (plan 10) | Free→paid conversion, trial conversion, MRR, churn, ARPU | Investor KPIs |

## 14.2 Tooling (in-house first)
- **Default: in-house event pipeline** (no third-party analytics):
  - `events` collection: `{_id, name, actor (HMAC of user id with a rotating salt, or anonymous id), props (schema-validated, no PII), ts, app_version, locale, theme}`, TTL 13 months.
  - Server-side events are written through a `track()` helper (queued through the plan 12 jobs, so requests aren't slowed). Client UI events are posted in batches to `POST /api/v1/events` (rate-limited, schema-checked).
  - **Aggregation jobs** (nightly, plus hourly for today) compute activation, D1/D7/D30 cohorts, funnels, the north star and revenue (from plan 10 data) into `metrics_daily`.
  - **Dashboards**: an admin-only page and API (plan 7 `admin.access`) with charts (Recharts) for the §14.1 KPIs and CSV export for investor updates. Optional self-hosted **Metabase** (open source) on a read-only database user for ad-hoc exploration.
  - Marketing-site traffic: aggregate the server/CDN access logs with a small script, or self-host **Umami / Plausible CE** (open source, cookieless) if richer web analytics are wanted.
- **Last resort (only with the author's explicit consent):** PostHog, self-hosted first and PostHog Cloud EU after that, if experimentation needs outgrow the in-house tools.
- **Consent:** cookieless or first-party mode by default (anonymous, aggregated, no cross-site tracking). Identified product analytics only after consent (plan 13), with a toggle in Settings › Privacy.
- **Server-side events** for the facts that matter (sign-up, value/goal/action created, check-in, report generated, invite sent/accepted, subscription started/canceled). They're reliable and not blocked by ad blockers. Client-side events only for UI interactions (onboarding step viewed, suggestion shown/accepted).
- **Event schema** in code (`analytics/events.py` + `src/analytics/events.js`): names, typed properties, no PII (no titles or free text, only ids, counts, template keys, locale, theme, role). Unknown events fail in tests.
- Investor dashboard: the weekly KPI view from the admin dashboard (above), exportable as CSV/PNG.

## 14.3 Feature flags & experiments
- **Feature flags (in-house)** for gradual rollout and kill switches: a `flags` collection reusing the plan 7 entitlement cache. Boolean or multivariate flags, rollout %, targeting by locale, role or cohort, sticky by user-id hash, plus an admin API. They're distinct from RBAC: flags are temporary rollout controls; entitlements are permanent product rules. Third-party flag services (PostHog, LaunchDarkly…) only with the author's consent.
- Use flags for every risky plan: new canvas (plan 4), report v2 (plan 2), SSE (plan 8 with polling fallback), social (plan 6, beta cohort first).
- **Experiments (in-house)**: onboarding variants, trial type (plan 10), pricing page layouts, suggestion ranking. Variants are assigned by deterministic hash buckets through the flags, exposures are logged as events, and a small `experiments` module analyses them (two-proportion z-test or Bayesian beta for conversion metrics). Minimum sample sizes are pre-registered; one primary metric per experiment.

## 14.4 User feedback & support
- **In-app feedback** widget (help menu: "Send feedback / Report a bug / Request a feature"), with an optional screenshot. It attaches the app version, route, locale, theme and request id (no PII beyond the user id). Feedback is stored in a `support_tickets` collection (admin API: status, assignee, replies sent by email through plan 11), and optionally mirrored to a private repository issue.
- **NPS / CSAT micro-surveys**: after a weekly review (plan 2) or 30 days of use, max once per quarter, dismissible.
- **Help center (in-house)**: static localized pages in the SPA (Markdown in the repo, rendered at build time), a short FAQ for the core concepts (values, goals, targets, actions, report score), linked from "?" tooltips (plan 1 help-text shortening relies on it).
- **Support process (in-house)**: the support@ mailbox on the domain's own mail plus `support_tickets` (incoming emails turned into tickets by the plan 11 inbound mailbox job), response targets, and an admin API lookup (plan 7) for support staff with audit logging. Hosted help-desk tools (Help Scout, Crisp…) only with the author's consent.
- **Public roadmap / changelog** page (in-app "What's new" after releases), which builds trust with early users.

## 14.5 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Event schema, in-house events pipeline (`events` collection, `track()`, batch endpoint), consent wiring, no-PII tests | 2.5 d |
| 2 | Aggregation jobs + admin KPI dashboard (activation, north star, cohorts, revenue) + CSV export | 2.5 d |
| 3 | In-house feature flags + experiments module; wrap plans 2/4/6/8 behind flags | 2 d |
| 4 | In-app feedback → `support_tickets` + admin API, NPS micro-survey, "What's new" | 2 d |
| 5 | Help center pages (en/ru/es) + support mailbox → tickets | 1 d dev + content |
| **Total** | | **≈ 10 dev-days** |

Do phase 1 **before** the private beta: retention data from the earliest users is the most valuable and can't be recovered later.
