# Admin KPI dashboard

Task I-14.07 (plans/14 §14.1). Page: `/admin/kpis` (`frontend/coresync/src/routes/AdminKpis.js`, linked from
Settings › Security for admins). API: `backend/src/analytics/admin_controller.py`; columns:
`backend/src/analytics/dashboard.py`. Data: `metrics_daily` (I-14.06, rebuilt from analytics events nightly and
hourly for today).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/metrics?days=30` (or `from=YYYY-MM-DD&to=YYYY-MM-DD`, ≤ 400 days) | `{columns: [{key, description}], items: [row per day], from, to}` |
| `GET /api/v1/admin/metrics.csv?…` | Same rows as CSV (`coresync-kpis-<from>-<to>.csv`), for investor updates |

Both use the gate of every admin endpoint (admin role, MFA, fresh login, audit). The page shows charts for: north
star (users with a done check-in in 7 days), DAU / WAU / MAU, sign-ups (all, and with analytics consent),
activation within 24 h, D1 / D7 / D30 retention by sign-up day, follow-through rate, NPS, AI drafts (acceptance and
thumbs-up rates over 7 days, I-16.11; columns `ai_*` in the CSV). Each chart has a text
summary of the latest values, an accessible name, distinct line styles (solid / dashed / dotted), and a "Show the
numbers" table.

**Reading the numbers:** user-based metrics count only users who gave analytics consent (I-14.05); sign-ups count
everyone. Rates are empty until known (D30 needs 31 days). Today's row is marked "(so far)".

Decision: charts are plain SVG like the report history (I-02.18) instead of Recharts — no new dependency, and app
CSS/JS budgets stay as they are. Revenue KPIs (MRR, churn, conversion) come with plan 10's billing data;
`subscriptions_started` / `subscriptions_canceled` are already in the CSV.
