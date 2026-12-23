# I-02.17 · Report snapshots: store and API

| Field | Value |
|-------|-------|
| **ID** | I-02.17 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.08 |
| **Source** | [`02-report.md`](../../02-report.md) §2.7, §2.9 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `reports` collection per §2.7 with `(user_id, created_at desc)` index
- [x] 2. `POST /users/{id}/reports` (rate-limited 5/day), `GET …/reports?limit=&before=`, `GET …/reports/{rid}`
- [x] 3. `report/store.py` + tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/report/store.py`: `load_inputs` (shared with the live v2 report), `create_snapshot(db, user, today, trigger)` → `{_id, user_id, created_at, trigger, algorithm_version, period, rules, inputs, metrics, insights}`; inputs compact (targets as `has_*`, check-ins packed per action as one char per look-back day), `reproduce(snapshot)`, `list_snapshots(limit ≤ 50, before)`, `get_snapshot` (without inputs). Insights are stored unfiltered (dismissals are a view concern).
- API: `POST /users/<id>/reports` (5 per day) → summary 201, `GET /users/<id>/reports?limit=&before=`, `GET /users/<id>/reports/<rid>`. Index `REPORT_INDEXES`, migration `0020` (next **0021**). `reports` was already in the deletion cascade.
- Retention by role (free 4 / advanced 12 months) is plan 7; weekly snapshots I-02.21.
- Tests: `backend/test/test_report_snapshots.py`.

## Value

Reports are saved with their inputs and algorithm version, so progress can be shown and any past report reproduced.

## Acceptance criteria

- [x] Snapshot ≤ 20 KB (8 values, 30 goals, 60 actions, 300 check-ins in the test)
- [x] Re-running the engine on stored inputs reproduces stored metrics

