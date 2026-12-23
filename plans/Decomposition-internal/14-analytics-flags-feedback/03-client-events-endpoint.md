# I-14.03 · Client events batch endpoint

| Field | Value |
|-------|-------|
| **ID** | I-14.03 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-14.02 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /api/v1/events` (batch, schema-checked, rate-limited)
- [x] 2. FE batching client with flush on hide
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/controller/analytics_controller.py` `POST /api/v1/events` `{anonymous_id, locale?, theme?, events:[{name, props}]}` → 202 `{accepted, rejected:[{index, code}]}`; per-event codes `event.invalid|unknown|server_only|invalid_props`, batch 400 codes `batch.invalid|empty|too_large|anonymous_id`. Max 50/batch, 60 req/min/IP, server timestamps, no login. Stored via `analytics.tracking.dispatch()` (job queue with Redis, inline otherwise; `track()` uses it too).
- FE: `src/analytics/client.js` `trackEvent(name, props)` (schema-checked, throws outside production), batches of 20, 10 s timer, flush on `visibilitychange`→hidden and `pagehide` with `keepalive`, no cookies; `setAnalyticsContext({locale, theme})`. Anonymous id in sessionStorage (`coreSyncAnonId`), new per browser session. Tests `src/__tests__/util/analyticsClient.test.js`.
- No UI calls `trackEvent` yet (call sites come with the onboarding/suggestions/report screens). Identified events after consent: I-14.05.

## Value

UI interactions (onboarding step viewed, suggestion accepted) are measured to improve the product.

## Acceptance criteria

- [x] Invalid events rejected with a code (`backend/test/test_client_events.py`)

