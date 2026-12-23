# I-14.07 · Admin KPI dashboard with CSV export

| Field | Value |
|-------|-------|
| **ID** | I-14.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-14.06, I-07.09 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 Dashboards |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Admin-only route with Recharts charts for §14.1 KPIs
- [x] 2. CSV export; accessible charts
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** backend `analytics/dashboard.py` (fixed, documented COLUMNS flattening `metrics_daily`: signups, DAU/WAU/MAU, north star, check-ins, follow-through rate, goals achieved, cohort size, activation, D1/D7/D30 retention, NPS, CSAT, subscriptions; `date_range` days or from/to ≤ 400 days; `to_csv`) + `analytics/admin_controller.py` (`GET /api/v1/admin/metrics`, `GET /api/v1/admin/metrics.csv` with filename; admin gate). SPA `/admin/kpis` (`routes/AdminKpis.js`, lazy, RequireAuth): 7 plain-SVG line charts (north star, active users, sign-ups, activation, retention, follow-through, NPS) each with latest-value text, accessible name, solid/dashed/dotted lines and a 'Show the numbers' table; 30/90/365-day range; CSV download; non-admins see 'admins only' and nothing is fetched; API errors (MFA/reauth) shown with a link to security settings. Link in Settings › Security for admins (`components/StaffLinks.js`). i18n en/ru/es (`common:admin_kpis.*`). **Decision: no Recharts** (plain SVG like I-02.18; no dependency); inline SVG styles because importing the report CSS module split it into its own chunk and hit the 35 KB CSS budget. Tests `backend/test/test_admin_kpis.py`, `__tests__/routes/adminKpis.test.js` (incl. axe). Docs `docs/analytics/kpi-dashboard.md`.

## Value

Founders see activation, retention and follow-through at a glance and can export them for investor updates.

## Acceptance criteria

- [x] Only `admin.access` can open it

