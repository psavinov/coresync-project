# I-14.02 · `events` collection and `track()` helper

| Field | Value |
|-------|-------|
| **ID** | I-14.02 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.01, I-12.08 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `events {name, actor (HMAC with rotating salt), props, ts, app_version, locale, theme}` TTL 13 months
- [x] 2. `track()` enqueues via jobs
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/analytics/tracking.py` — `track(name, props, *, user_id=None, anonymous_id=None, locale=None, theme=None)` (also `from analytics import track`). Validates with `validate_event`; `actor` = `u:` + HMAC(user id, period salt) or `a:<anonymous id>`; doc `{_id, name, actor, salt_id, props, ts, app_version, locale, theme}`.
- Salts: `analytics_salts` one per `ANALYTICS_SALT_ROTATION_DAYS` period (default 90), created by race-safe upsert, cached per process; TTL deletes a salt 35 days after its period ends (`SALT_OVERLAP`, so I-14.06 can link D30 cohorts across a rotation; after that old events are unlinkable).
- Writing: job `jobs/analytics.record_analytics_event` (queue `analytics`) when Redis is configured, inline otherwise; event `_id` makes retries idempotent. Schema errors raise in dev/tests, are logged in production; other failures never raise.
- Migration `0007_analytics_events_indexes`: TTL 396 d on `events.ts`, `name+ts`, `actor+ts`, TTL on `analytics_salts.delete_at`. Config: `APP_VERSION`, `ANALYTICS_SALT_ROTATION_DAYS`.
- Tests: `backend/test/test_analytics_tracking.py`. Consent gating is I-14.05; batch endpoint I-14.03; call sites I-14.04.

## Value

Server-side facts (sign-up, check-in, report generated …) are recorded reliably without slowing requests.

## Acceptance criteria

- [x] No raw user ids stored (`test_track_stores_pseudonymous_event`, also checked on the queued job message)

