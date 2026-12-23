# I-14.06 · Aggregation jobs → `metrics_daily`

| Field | Value |
|-------|-------|
| **ID** | I-14.06 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-14.02, I-12.08 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.1–14.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Nightly + hourly-for-today jobs writing `metrics_daily`
- [x] 2. Definitions exactly as §14.1
- [x] 3. Tests on synthetic events
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `backend/src/analytics/metrics.py` computes one `metrics_daily` doc per UTC day purely from `events` (definitions in the module docstring, following §14.1): north star (users with ≥ 1 done check-in in 7 days), DAU/WAU/MAU, check-ins per WAU, report views, follow-through rate, goals achieved, sign-ups (by method), cohort activation in 24 h (≥ 3 values, ≥ 1 goal, ≥ 1 action), D1/D7/D30 retention and a 7-day funnel (`None` until the window is over), subscription starts/trials/cancels.
- Jobs (`jobs/analytics.py`, scheduled in `jobs/scheduler.py`): `aggregate_metrics_daily` 01:10 UTC recomputes the last 32 days (so D30 fills in); `aggregate_metrics_today` hourly at :05.
- Users = consenting `u:` actors only; no-consent events count only in totals. Actors of one user are linked across salt rotations in memory (`actor_links`, salts kept 35 days after rotation), nothing stored.
- Gaps: "goal with targets" isn't in the event schema (any goal counts for activation); retention by acquisition channel needs a channel prop; MRR/churn wait for billing (plan 10); social metrics wait for plan 6. In-memory windows are fine for beta volumes; move to aggregation pipelines if events grow past a few million per month.
- Tests: `backend/test/test_analytics_metrics.py` (synthetic events: cohort, windows, open windows, reproducibility, salt rotation, schedule).

## Value

Computes activation, D1/D7/D30 cohorts, funnels and the north star (weekly follow-through users) automatically.

## Acceptance criteria

- [x] Metrics reproducible from raw events

