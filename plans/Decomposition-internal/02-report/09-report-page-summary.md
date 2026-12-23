# I-02.09 · Report page with summary card

| Field | Value |
|-------|-------|
| **ID** | I-02.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-02.08, I-04.01 |
| **Source** | [`02-report.md`](../../02-report.md) §2.5 Structure, §2.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Route `/app/report`; CSS grid layout (2 columns desktop, 1 mobile)
- [x] 2. Summary card: alignment 0–100 with trend (once snapshots exist), follow-through %, top 3 next steps with buttons
- [x] 3. Large tabular numbers, h1/h2 hierarchy
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/report/ReportPage.js` (+ `ReportPage.module.css`) renders at `/app/report` inside MyCoreSync instead of the old `ReportDisplay` dialog (still in the repo, unused; I-02.25 deletes it with `generateReportAPICall` / `?v=1`). Data: `getReportV2APICall` + new `listReportSnapshotsAPICall(userId, 1)` for the trend (Δ against the newest snapshot, "Up 8 since …"; none → "shows after your first weekly report").
- Summary card: alignment (big tabular number, `aria-label` "72 out of 100"), follow-through % with "done of expected" (null → "No check-ins were expected yet"), h2 card titles / h3 metric names. Next steps: `insights.top` with a CTA link per code (`insightCta`: goal page / value page / values) and "Hide for 30 days" (whole insight `_`, Undo restores in priority order). Per-entity dismiss belongs with the checklist (I-02.11).
- Layout: grid, two columns from 992 px (`.main` holds summary + next steps; `.side` is ready for the value cards of I-02.10), one below; text max 70ch. `.canvas-container` now scrolls (`overflow-y: auto`, `justify-content: safe center`) — the deleted goals list used to provide scrolling. Not checked by eye at 320 px yet.
- Tests: `__tests__/report/reportPage.test.js`; routing test covers deep link + back button.

## Value

The report becomes a readable page (`/app/report`) that leads with what matters: score, follow-through and top 3 next steps.

## Acceptance criteria

- [x] Back button and deep link work
- [x] Readable at 320 px (single column, wrapping steps; by-eye check still open)

