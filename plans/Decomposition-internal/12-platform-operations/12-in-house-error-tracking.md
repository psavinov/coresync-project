# I-12.12 · In-house error tracking (BE + FE + worker)

| Field | Value |
|-------|-------|
| **ID** | I-12.12 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-12.11 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6 Errors |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `error_events` grouped by fingerprint (TTL 90 d)
- [x] 2. `POST /api/v1/client-errors` (rate-limited) with server-side source-map lookup
- [x] 3. Admin list endpoint; email alert on new fingerprint via EmailSender
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Backend: `util/error_tracking.py` (fingerprints = type + top in-app frames, + normalised message for FE; upsert into `error_events`, `expires_at` = last_seen + 90 d, last 5 request ids, redacted with the logging rules, never raises), `util/sourcemaps.py` (dependency-free VLQ decoder; `SOURCEMAP_DIR`, bundle basenames only), migration `0006_error_events_indexes` (TTL + last_seen indexes).
- Hooks: unhandled Flask exceptions (`app_factory.handle_unexpected_error`), failed jobs (`ErrorTrackingMiddleware` in `jobs/runtime.py`, source `worker`, correlation id as request id), FE via `controller/error_controller.py` `POST /api/v1/client-errors` (30/min/IP, 202).
- Admin: `GET /api/v1/admin/errors[?source=&sort=count&limit=&offset=]`, `GET /api/v1/admin/errors/<fp>`, gated by the **interim** `decorator/staff_required.py` (`ADMIN_EMAILS`). Swap for the RBAC permission in I-07.09.
- Alert: the first occurrence of a fingerprint emails `ERROR_ALERT_EMAIL` (`jobs/alerts.send_error_alert` with Redis, inline otherwise). Compose sends it to Mailpit (`ops@coresync.local`).
- FE: `src/util/errorReporter.js` (window error/unhandledrejection, dedupe, max 10/page, skips expected ApiErrors, keepalive), installed in `index.js` for production builds only. Vite `sourcemap: 'hidden'`; `VITE_RELEASE` build arg. Compose mounts `frontend/coresync/build` into the API as `SOURCEMAP_DIR`.
- Tests: `backend/test/test_error_tracking.py`, `src/__tests__/util/errorReporter.test.js`.
- Not done (out of scope): resolve/ignore states for groups and an admin UI page (plan 07 admin console).

## Value

Errors are grouped, visible to staff and alerted on, with no third-party service.

## Acceptance criteria

- [x] A thrown FE error appears with a de-minified stack (verified against a real `vite build`: `index-*.js:41:58323` → `src/util/api/client.js:30:38`)

