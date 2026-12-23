# OWASP ZAP scan: findings and triage (I-13.16)

`make zap` (`scripts/zap-scan.sh`) scans the isolated E2E stack with OWASP ZAP (Docker image
`ghcr.io/zaproxy/zaproxy:stable`):

1. **Baseline (passive)** of the production SPA image (`web`: nginx + enforced CSP), spidered from `/`.
2. **Authenticated active scan of the API** from an OpenAPI document generated from the Flask routes
   (`scripts/zap/openapi_spec.py`): a seeded, verified user with a value, goal and action; every request carries
   its Bearer token. Logout, password change, session revocation and account deletion are left out (they would end
   the scan's own session; unit tests cover them). The events stream (`/events/*`) isn't scanned (long-lived SSE).

Reports land in `build/security/zap/` (`baseline.*`, `api.*`, HTML / JSON / Markdown). The script fails if any
**High** alert remains. Accepted findings are listed in `scripts/zap/rules.tsv`, each with its reason.

## Run

First run (before fixes): baseline 0 High / 0 Medium / 3 Low / 3 Info; API 0 High / 1 Medium / 4 Low / 4 Info, 224 URLs.

| Finding | Where | Verdict |
|---------|-------|---------|
| **Server error (500)** on `POST /auth/forgot` | `email` sent as a number, list, object or with a NUL byte: `find_user_by_email` passed non-strings to `re.escape`, and Mongo rejects NUL in a regex | **Fixed**: non-strings / NUL are never looked up (always the neutral "sent" answer); the `Email` type now rejects control characters. Regression tests in `test_hardening.py` |
| **Application Error Disclosure** (Medium) + **Unexpected Content-Type** | admin endpoints (`/api/v1/admin/errors*`, `/api/v1/admin/csp-reports`) answered 401/403 as `text/html` (decorator order: `staff_required` outside `returns_json`) | **Fixed**: `returns_json` wraps the staff check, so denials are JSON (90022 still matches the generic text: false positive, see below) |
| CSP report directive logged as sent | `POST /api/v1/csp-reports` logged ZAP's injected directive values | **Hardened**: only real directive names (`[a-z-]`) are accepted, so nothing attacker-shaped reaches logs or groups |
| Server error (503) on `POST /auth/fb` | Facebook login wasn't configured locally | Gone: the dormant endpoint was removed (SF-004) |
| Timestamp Disclosure (10096) | ALTCHA challenge `expires`, report timestamps | Ignored: public by design |
| COEP / COOP (90004) | SPA: COOP `same-origin-allow-popups`; no COEP. API: JSON only | Info: the Google sign-in popup needs `same-origin-allow-popups`; `require-corp` would block the GSI and Maps frames |
| CSP notices (10055) | `report-uri` is deprecated | Info: kept next to `report-to` on purpose (Firefox / older Safari) |
| Sensitive information in URL (10024) | `GET /email/unsubscribe?token=` | Info: RFC 8058 one-click links with signed, single-purpose tokens |
| **SQL Injection** (High, 40018) — second run | `GET /users/:id/report?v=4-2` gave the same page as `v=2` | False positive: there is no SQL (MongoDB), and `v` is ignored since the legacy report went (I-02.25). The parameter was dropped from the generated spec |
| **Server error (500)** — second run | `PATCH /users/:id/values/:id` with a NUL byte in `title` (case-insensitive uniqueness check uses `$regex`) | **Fixed**: `Title`, `Name`, `ShortText` reject control characters; `LongText` rejects NUL (newlines stay). Regression tests in `test_hardening.py` |
| Application Error Disclosure (90022) on `/api/v1/admin/*` | the generic JSON 403 text "is not allowed to access" | False positive (scoped out in `rules.tsv`) |
| Unexpected Content-Type (100001) | `/email/unsubscribe` (an HTML page by design), `/events/stream` (`text/event-stream`), the bare host URL | Accepted |
| Storable / cacheable content, modern web app, authentication request identified | — | Informational, no action |

## Confirmation run (after the fixes)

`make zap`: **0 High**. Baseline: 3 Low, 3 Info. API (86 operations, 224 URLs): 1 Medium (the 90022 false positive
above), 4 Low (the `/auth/fb` 503, COEP, timestamps, content types), 4 Info. Exit 0.

## OB-22 web-vitals beacon

`ZAP_SCANS=api ZAP_MAX_MINUTES=5 scripts/zap-scan.sh` with `POST /api/v1/telemetry/vitals` in the generated spec:
0 High, 4 Medium / 4 Low / 6 Info overall, none new. On the beacon: 15 × "Client Error response code" (Info: every
injected body is refused with 400 and counted, nothing observed) and 3 × "Unexpected Content-Type" (Low: the empty
204/400 answers were `text/html`) → **fixed**, both are now `application/json` (400 with the usual error body,
`INVALID_BEACON`).
