# B-080 · KPI dashboard renders under the fixed header: title, Period and "Download CSV" are covered and can't be clicked

| Field | Value |
|-------|-------|
| **ID** | B-080 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · `routes/AdminKpis.js` layout (app shell / top padding) |
| **Found in** | /admin/kpis (ADM-003..005) |
| **Related tasks** | I-14.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. App.js: `IN_APP` = /app, /settings and /admin, so the header shows the app nav on /admin/kpis. AdminKpis: top padding calc(90px + space-3) inline (no CSS module, CSS budget); `py-3` → `pb-3` because Bootstrap's !important padding overrode it. Testplan ADM-001/003/004/005 now asserts the header doesn't cover the controls, shows Today, and mouse-clicks Download CSV: passes on the E2E stack.


## Description

On /admin/kpis the page content starts at the top of the viewport, beneath the fixed header (header bottom 90 px; h1 top 35 px, Period/Download CSV 40–71 px at 1280×900). The header intercepts pointer events, so the Period select and Download CSV can only be used with the keyboard. The header also shows the landing navigation (Home, About, Pricing, Contact) instead of the app navigation.

## Steps to reproduce

1. Log in as an admin (with two-step).
2. Open /admin/kpis.
3. Try to click "Download CSV" or the Period select.

## Expected

"KPI dashboard" heading and controls below the header, clickable; app header like other signed-in pages.

## Actual

Heading half hidden; Period and Download CSV under the header; clicks land on the header. Keyboard (Tab + Enter) works and the CSV downloads; `GET /api/v1/admin/metrics.csv` returns 200 text/csv.

## Analysis

Render the route inside the same app layout as /app pages (which offsets the fixed header), or add the header-height top padding to the page container.

## Acceptance criteria

- [x] Controls are not covered at any width
- [x] Header shows the app navigation
- [x] E2E clicks Download CSV and gets a file
