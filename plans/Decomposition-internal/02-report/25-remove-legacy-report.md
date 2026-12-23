# I-02.25 · Remove the legacy report modal and v1 payload

| Field | Value |
|-------|-------|
| **ID** | I-02.25 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-02.09, I-02.11, I-02.15 |
| **Source** | [`02-report.md`](../../02-report.md) §2.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Delete `ReportDisplay` modal and old FE prose
- [x] 2. Remove `?v=1` payload branch and its tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. FE: deleted `canvas/ReportDisplay.js` (and its test), `generateReportAPICall`, the html2pdf.js dependency and its setupTests mock, the legacy report CSS in `canvas.module.css`, and unused `report.json` keys (`title`, `title_short`, `pdf.download*`, `pdf.failed`, `overview.title/value/score/explanation/not_available`, three old `insight.*` entries); wording rows 24/25 retired in `enCatalogue.test.js`. BE: `GET /users/<id>/report` always returns v2 (`?v=1` is ignored); `legacy_report` removed; the old scenarios in `test_report_and_misc.py` and `test_archive.py` now assert on v2 insight codes / `by_value`.

## Value

Less code and one source of truth for the report.

## Acceptance criteria

- [x] No references to the old report remain

