# I-13.03 · CSP violation report endpoint

| Field | Value |
|-------|-------|
| **ID** | I-13.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-13.02 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /api/v1/csp-reports` (rate-limited) storing grouped reports; admin listing
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `POST /api/v1/csp-reports` (`controller/csp_report_controller.py`, `util/csp_reports.py`): accepts both `application/csp-report` (report-uri) and `application/reports+json` (report-to, `csp-violation` entries only, ≤ 20 per request), body ≤ 64 KB, anonymous, rate-limited 60/min per IP, always 204. Grouped in `csp_reports` by directive + blocked URL + page + source file (count, first/last seen, last sample + UA); TTL 30 days after last seen (migration 0028). URLs are cut to origin + path (tokens in query strings never stored). Staff list: `GET /api/v1/admin/csp-reports?directive=&sort=count`.
- SPA policy (`src/security/headers.js`): `report-uri <API>/api/v1/csp-reports` + `report-to csp` and a `Reporting-Endpoints` header; sent in both enforce and report-only modes.
- E2E: Chromium batches report-to deliveries (up to ~1 min) and sends no reports for `page.route`-fulfilled pages, so the test serves its own page from a local http server with a report-uri-only policy. Playwright sees the report request but not its response; storage is covered by the backend tests.
- Retention table (`docs/privacy/retention.md`) and threat model gap list updated.

## Value

Shows which resources a CSP would block before it's enforced.

## Acceptance criteria

- [x] Violations from a test page are recorded (`e2e/tests/csp.spec.js` › test page → report-uri → API; storage in `backend/test/test_csp_reports.py`)

