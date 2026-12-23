# I-02.19 · Compare two report snapshots

| Field | Value |
|-------|-------|
| **ID** | I-02.19 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.17 |
| **Source** | [`02-report.md`](../../02-report.md) §2.7 Compare |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/reports/compare?a=&b=` diff: values/goals added/removed, status changes, score and completion deltas
- [x] 2. Compare view UI with two snapshot pickers
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- BE done — `report/compare.diff(older, newer)` (values/goals added/removed, goals achieved, goals with new targets, value status changes, per-value importance/effort deltas, alignment / follow-through / check-in deltas, `same_algorithm`) and `GET /users/<id>/reports/compare?a=&b=` (any order, 404 for other users). Tests `backend/test/test_report_compare.py`.
- (done): `src/report/Compare.js` `CompareSection`, a collapsible "Compare reports" card on the report page (not a separate route). Two `<select>` pickers over the latest 26 snapshots (`listReportSnapshotsAPICall`), defaulting to the latest two; the pair lives in the URL (`/app/report?a=&b=`, replace), and a shared link opens the section. Shows score and follow-through from → to, values added/removed, goals added/removed/achieved (named from loaded goals), a note when the algorithm version differs, and the "why" reasons for that pair. Fewer than two snapshots → explains that a weekly report is saved every Sunday. Tests in `__tests__/report/reportPage.test.js`.

## Value

Users (and their coach) can see exactly what changed between two points in time.

## Acceptance criteria

- [x] Diff is correct for fixture snapshots

