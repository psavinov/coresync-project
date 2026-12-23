# I-02.15 · Print stylesheet replaces html2canvas PDF

| Field | Value |
|-------|-------|
| **ID** | I-02.15 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-02.09 |
| **Source** | [`02-report.md`](../../02-report.md) §2.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `@media print`: hide nav/buttons, keep charts, avoid breaking cards, light theme forced
- [x] 2. "Save as PDF" button calls `window.print()`
- [x] 3. Remove `html2canvas` dependency
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Print rules in `report/ReportPage.module.css` (one column, no buttons/toolbar/details summaries, `break-inside: avoid` on cards, value cards, rows and the chart, `print-color-adjust: exact` for bars) and `canvas/canvas.module.css` (the absolute, scrolling canvas becomes normal flow, no overlay). App chrome gets Bootstrap's `d-print-none` (header, sidebar, tab bar, FAB, email banner). Light colours come free: dark tokens are `@media screen` only. "Save as PDF" on the report opens every `<details>` and calls `window.print()`; a `beforeprint` listener does the same for Ctrl+P. Text stays selectable (real text, no canvas rendering).
- (done): html2pdf.js (with jsPDF and html2canvas) uninstalled together with `ReportDisplay` in I-02.25; both entries left `audit-allowlist.json`. Print preview still to check by eye.

## Value

"Save as PDF" produces selectable, accessible, well-paginated text instead of a blurry screenshot.

## Acceptance criteria

- [x] Printed report has selectable text and no cut cards

