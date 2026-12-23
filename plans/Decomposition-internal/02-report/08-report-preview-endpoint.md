# I-02.08 · `GET /report?preview=true` returns the v2 payload

| Field | Value |
|-------|-------|
| **ID** | I-02.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.07 |
| **Source** | [`02-report.md`](../../02-report.md) §2.9 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Wire engine into `report_controller.py`; payload `{metrics, insights, inputs_summary, algorithm_version}`
- [x] 2. Drop duplicated values/goals arrays from the payload (FE has them)
- [x] 3. Keep the v1 payload behind `?v=1` until the new page ships
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `GET /users/<id>/report` now returns v2 `{algorithm_version, metrics (alignment, follow_through, effort_basis, by_value), insights {problems, top, wins}, inputs_summary {today, follow_through, counts, rules}}`; no values/goals arrays. Inputs: active values/goals/actions (projected fields) + action_logs for the last max(30, 28, stale+1) days; `today` = user's local date.
- `?v=1` returns the legacy payload; FE `generateReportAPICall` and `test_archive` pin `?v=1` until the new page (I-02.09+) ships — drop the param then.
- Tests in `backend/test/test_report_and_misc.py` (v2 payload, empty user, < 20 KB for 8 values / 30 goals / 60 actions, auth).

## Value

Users get an up-to-date report computed on demand, without saving anything.

## Acceptance criteria

- [x] Response size < 20 KB for a typical user
- [x] Controller tests

