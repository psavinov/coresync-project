# 15. API v1, mobile apps & integrations plan

**Status:** API part implemented; mobile apps and calendar sync are pending · [tracker](Decomposition-internal/PROGRESS.md) · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why it's needed:** the one-pager targets **standalone mobile apps by Q3 2027**. The API has no versioning, documentation or pagination (BE-29 is still open), and its auth is browser-cookie based (plan 03), which native apps can't use as is. The only integration (Google Calendar) is a one-way, client-side export that breaks when the user's Google token expires.

## 15.1 API standards (do first, cheap now, expensive later)
- **Versioning:** serve everything under **`/api/v1`** (keep current paths as aliases for one release, then redirect). Breaking changes go to `/api/v2`; additive changes stay in v1.
- **OpenAPI 3.1 spec** generated from the Pydantic models (e.g. **flask-smorest** or **spectree**), published at `/api/v1/openapi.json`, with a Redoc page for staff in staging. CI fails if the spec changes without a version or changelog entry (`oasdiff`).
- **Pagination** on all list endpoints (values, goals, actions, inbox, reports, contacts, messages): cursor-based `?limit=&cursor=`, response `{items, next_cursor}`. Values, goals and actions can keep an `all=true` mode for the canvas while counts are small.
- **Consistent errors:** `{code, message, fields?}` (already started in plan 1), documented per endpoint.
- **Idempotency keys** (`Idempotency-Key` header) for creates from mobile (flaky networks → duplicate goals today).
- **ETags / `If-Match`** for updates, to detect concurrent edits from two devices (last-write-wins otherwise).
- **Typed client generation** (`openapi-typescript` → typed fetch client) used by the web app and later the mobile apps. It replaces hand-written wrappers.

## 15.2 Mobile apps

### Technology choice

| Option | Effort | Pros | Cons |
|--------|--------|------|------|
| **A. PWA only** (plans 4, 11) | low | One codebase, installable, Web Push (iOS 16.4+ when installed) | Not in app stores; iOS push only when installed; no native widgets |
| **B. Capacitor wrapper around the existing React app** (recommended next step) | medium (≈ 3–4 weeks) | Reuses ~95 % of code; store presence; native push (FCM/APNs), secure storage, haptics, local notifications for reminders even offline | Web-view feel unless the UI is mobile-first (plan 4 makes it so) |
| C. React Native (Expo) rewrite of the UI, sharing API client, i18n JSON and logic | high (≈ 3–4 months) | Best native UX, widgets, background tasks | A second UI codebase |

Recommendation: **A at launch → B for the stores in 2027 → C only if traction demands native-grade UX.**

### What the backend needs for native clients
- **Token transport:** native apps can't rely on the browser httpOnly cookie. Add a **mobile refresh flow**: `POST /api/v1/auth/token` with `client: "ios"|"android"` returns the refresh token **in the body** for storage in the OS keychain/keystore (Capacitor Secure Storage), using the same `sessions` rotation and reuse detection (plan 03). The web keeps the cookie flow. CSRF checks apply to the cookie flow only.
- **Sign in with Apple** is **required by App Store rules** when Google login is offered, so add it (backend id-token verification like Google, plus Facebook login FE if kept).
- **Native push:** register device tokens (`devices {user_id, platform, token, app_version, locale}`) and send via **FCM** (Android, and iOS through APNs) from the plan 11 delivery router.
- **In-app purchases:** app stores require their own billing for digital subscriptions bought in-app. Handle it **in-house** with the official, free store APIs: **App Store Server API + App Store Server Notifications v2** and **Google Play Developer API + Real-time Developer Notifications**. They feed a `store_subscriptions` collection that maps to plan 7 role assignments (the same pattern as the Stripe webhooks in plan 10). RevenueCat is a last resort only with the author's consent (or a reader-app style "manage subscription on the web" where allowed).
- **Deep links / universal links** (`coresync.me/app/goals/:id`) shared between web and apps; **forced-update** check (`/api/v1/app-config` with the minimum supported version).
- **Offline:** cache values, goals and today's actions; queue check-ins offline and sync with idempotency keys (plan 2 check-ins are the main offline use case); local notifications as a fallback for reminders.

## 15.3 Integrations

| Integration | Value | Approach | Est. |
|-------------|-------|----------|------|
| **Calendar feed (ICS)** | Works with Apple, Google and Outlook calendars, read-only, no OAuth | Per-user secret URL `GET /api/v1/calendar/<token>.ics` with recurring events (RRULE from actions), regenerate/revoke token in Settings | 2 d |
| **Google Calendar (server-side)** | Reliable two-way-ish sync (create/update/delete events when actions change) | OAuth with offline access (refresh token encrypted at rest), a `calendar_links` collection, sync job (plan 12), webhook push notifications from Google for external edits (optional). Replaces today's client-side export, whose access token expires after 1 h | 5 d |
| **Apple Health / Google Fit** (mobile only) | Auto-complete health actions (steps, workouts) | Capacitor plugins → check-ins with `source: "health"` | 4 d (later) |
| **Zapier / Make (webhooks)** | Power users automate ("when I complete X, log in Notion") | Outgoing webhooks per user (signed), events: action completed, goal achieved, report ready. Premium entitlement (plan 7) | 3 d (later) |
| **Import** | Lower switching cost | CSV/JSON import of goals and habits (templates for common apps) | 2 d (later) |

## 15.4 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | `/api/v1` prefix + aliases, OpenAPI generation, error schema, pagination, idempotency keys, ETags; typed TS client in the web app | 5 d |
| 2 | ICS calendar feed | 2 d |
| 3 | Server-side Google Calendar sync (replaces the client-side export) | 5 d |
| 4 | Mobile auth flow (body refresh tokens), Sign in with Apple, devices + FCM push, app-config/forced update | 4 d |
| 5 | Capacitor wrapper, store builds, deep links, offline check-ins, local notifications, in-house App Store / Google Play subscription validation | 18–23 d |
| 6 | Health integrations, outgoing webhooks, import | later |
| **Total (1–4)** | | **≈ 16 dev-days**; mobile apps (5) ≈ 4–5 weeks |
