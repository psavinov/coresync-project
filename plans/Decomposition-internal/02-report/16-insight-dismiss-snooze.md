# I-02.16 · Dismiss or snooze an insight for 30 days

| Field | Value |
|-------|-------|
| **ID** | I-02.16 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-02.07 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Actionability |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Collection `insight_dismissals {user_id, code, entity_id, until}` with TTL
- [x] 2. `PUT /users/{id}/insights/{code}/{entity_id}/dismiss {until}` and engine filtering
- [x] 3. FE dismiss menu on each insight
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `util/insight_dismissals.py` (`dismiss` default 30 days, capped at a year; `restore`; `active`) on `insight_dismissals` (unique user+code+entity, TTL on `until`; migration `0019`, next **0020**; in the account-deletion cascade). `report.insights.without_dismissed` drops dismissed entities (count and `missing` follow; `_` hides a whole insight) and recomputes `top`; the v2 report applies it.
- API: `PUT /users/<id>/insights/<code>/<entity_id>/dismiss {until?}` (404 unknown code, `INVALID_DATE` for bad or past `until`), `DELETE` the same path restores.
- FE: Today's insight has "Hide for 30 days" (whole insight, Undo toast); the report page (I-02.09+) should add a per-entity menu using `dismissInsightAPICall`.
- Tests: `backend/test/test_insight_dismissals.py`, FE todayView test.

## Value

Users who made an intentional choice ("I know, it's on purpose") stop being nagged.

## Acceptance criteria

- [x] Dismissed insight disappears and returns after `until`

