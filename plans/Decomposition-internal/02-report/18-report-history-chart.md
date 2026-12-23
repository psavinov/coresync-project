# I-02.18 · Report history chart

| Field | Value |
|-------|-------|
| **ID** | I-02.18 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.17 |
| **Source** | [`02-report.md`](../../02-report.md) §2.7 History view |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Route `/app/report/history`: line chart (alignment + follow-through), per-value toggle
- [x] 2. Markers for "goal achieved" and "value added"
- [x] 3. Fill value-card sparklines and summary trend arrow from snapshots
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `/app/report/history` (App route + `reportHistory` flag through CanvasRoute → MyCoreSync) renders `src/report/ReportHistory.js`: plain-SVG line chart of the last 52 snapshots on one 0–100 axis — alignment (solid, `--cs-chart-1`) and follow-through % (dashed, `--cs-chart-2`); "Show" select switches to one value's importance vs. effort share. Markers: square = goals achieved, triangle = values added since the previous snapshot. Legend + end labels, hover crosshair + tooltip, `<figcaption>`, numbers table in `<details>`. "History" link in the report toolbar.
- BE: snapshot list summaries (`report/store.summary`) now also carry `by_value {importance, effort}`, `values` (ids) and `goals_achieved` (ids); the list projection drops only `inputs.actions`/`inputs.logs`.
- Step 3: the summary trend already comes from the newest snapshot (I-02.09). Value-card sparklines stay weekly done check-ins from logs (snapshots hold no per-value weekly follow-through).
- Dataviz validator: chart-1..4 pass every check in light; in dark they pass CVD separation and contrast but sit above the dark lightness band (L 0.72–0.77 vs. ≤ 0.70) — design-token decision for plan 09 (I-09.16), not changed here; series also differ by dash and marker shape.
- Tests: `__tests__/report/reportHistory.test.js`, BE `test_report_snapshots.py`. Not checked by eye.

## Value

Users see their alignment and follow-through improve over weeks, the strongest retention lever.

## Acceptance criteria

- [x] Chart has a text alternative
- [x] Works with 1 snapshot (empty state) and 100 snapshots

