# SF-001 · Gunicorn and proxy access logs record raw paths with user ids and URL credentials

| Field | Value |
|-------|-------|
| **ID** | SF-001 |
| **Type** | Security finding · Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | Yes: gunicorn/nginx log format lives in the repo; testable on the local stack |
| **Area** | Ops · logging |
| **Found in** | SR-05 (manual), confirmed in SR-01 data map |
| **Reference** | ASVS V16.2.5 / V14.2.1 (sensitive data in URLs/logs), CWE-532, GDPR Art. 5(1)(c), 32 |
| **Related tasks** | SR-01, SR-05, SR-20, I-12.11, I-15.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 85e8165: proxy and SPA nginx now log `method masked-path status bytes rid` (no query string, no Referer/UA; calendar/avatar/storage tokens → `:token`, user ids → `:id`); gunicorn `--access-logfile` removed (the app log is already pseudonymous). Verified on the real prod-override stack: grep for URL tokens in proxy and api logs → 0. Client IP stays in the proxy log for incident response, decision recorded in `docs/privacy/retention.md`.
- Decision (owner, REPORT.md §3): Fix at production setup.
- Not fixed in SR-05: changing what operators get in their logs (IPs for incident response) is an ops decision, and the user asked for no functional changes in this pass. Next step: owner picks option A or B below.

## Description

The app's own request log is deliberately pseudonymous (route template + HMAC of the user id, `util/logging_setup.py`,
I-12.11). But gunicorn runs with `--access-logfile -` (`backend/Dockerfile:50`) and the proxy/web nginx use the default
`combined` access log, so every request is logged a second time with the **raw path and query**, client IP, User-Agent
and Referer. Paths carry user ids (`/api/v1/users/<id>/…`) and bearer credentials that live in the URL:
`/api/v1/calendar/<token>.ics` (long-lived calendar feed credential), `/api/v1/avatars/<token>` and
`/api/v1/storage/<token>` (signed object URLs, ≤ 1 h), `/email/unsubscribe?t=<token>` (no expiry).

## Impact

Anyone with log access (operator, log shipper, a future log SaaS) can read a user's calendar feed (action titles and
schedule, possibly special-category) until the user rotates it, and can link raw user ids to IPs and devices, which the
pseudonymous app log was designed to avoid. Likelihood low (insider / log leak), impact medium → Medium.

## Steps to reproduce / evidence

1. Local stack, open the app with an avatar shown.
2. `docker logs coresync-api-1 | grep avatars/` → `"GET /api/v1/avatars/<REDACTED> HTTP/1.1" 200 … "Mozilla/5.0 …"` (one line found, token redacted here).
3. The same log shows `/api/v1/users/<raw id>/…` for every API call.

## Expected

Logs carry no credentials and no raw user ids (same policy as the app log); IPs only where retention and purpose are documented.

## Analysis

- Option A (smallest): drop `--access-logfile -` from gunicorn (the app log already has method, route, status, duration, hashed user) and give nginx a `log_format` that logs `$uri` with token segments masked (`map` on `^/api/v1/(calendar|avatars|storage)/` → mask) and without `$args`.
- Option B: keep raw logs but document them in the RoPA/retention (≤ 30 d, access-restricted) and accept the calendar-token exposure.
- Similar spots: monitoring (`monitoring/`), any future log shipping; Referer from the SPA is already `strict-origin-when-cross-origin`/`no-referrer` on unsubscribe.

## Acceptance criteria

- [x] No URL credential or raw user id in any container log for a normal session (grep test on the E2E stack)
- [x] Decision on IP logging recorded in `docs/privacy/retention.md`
