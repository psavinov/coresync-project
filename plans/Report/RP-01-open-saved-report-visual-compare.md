# RP-01 · Time travel: open any saved report, and compare two of them visually

| Field | Value |
|-------|-------|
| **ID** | RP-01 |
| **Type** | Report feature |
| **Status** | 🟨 In progress |
| **Phase** | P1 · See the past |
| **Estimate** | 3.5 d |
| **Depends on** | — |
| **Related tasks** | I-02.17, I-02.18, I-02.19, I-02.24, I-08.18, I-07.14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Report/sync-report.py`.

- [x] 1. Scope confirmed against the code (what exists, what changes) and the open items it depends on
- [x] 2. Backend implemented (engine/store/API) with unit tests; OpenAPI and `schema.d.ts` regenerated
- [x] 3. Frontend implemented, localized (en, es, ru), with vitest and axe checks
- [ ] 4. Verified in the running app: light + dark × 375 / 768 / 1280 px, keyboard and screen reader, print
- [x] 5. E2E and testplan (`testplans/10-report-and-review.md`) updated, help text updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Implemented (backend, frontend, en/es/ru, vitest + axe, testplan REP-024/030/032/034/035 updated and
  REP-038…043 added, Playwright REP-038/040/041 written, help article `report-score.md` extended). Step 4 open: the
  owner checks it by hand on :8080 (light + dark × 375 / 768 / 1280, keyboard, screen reader, print); E2E not run.
- Simplifications, decided while building (keep it small):
  - Compare keeps the two native `<select>`s (they're the best picker on a phone) instead of a custom list; the list
    of saved reports with "Compare with the one before" lives in History's table, which is now open by default.
  - No range switch on the history chart (it shows the up to 52 reports the plan keeps; retention already bounds it).
  - Digest e-mail: N/A, digest lines carry no per-notification links (one "open the app" link).
  - RI-003 (phone order, section chips) not done here: left for RP-05, which reworks the phone experience anyway.

## Why (what's there today)

- **A saved report can't be opened.** `GET /users/{id}/reports/{report_id}` exists (`report_controller.get_report_snapshot`) and the store can even re-run a snapshot (`store.reproduce`), but no screen calls it: `report.api.js` has no call for it and there is no `/app/report/:id` route (plan 02 §2.8 promised one). The history page shows two lines and a table of numbers; a point on the chart leads nowhere.
- **"Your weekly report is ready" opens the live report**, not the one that was just saved (`InboxPopover.js`: `'report.ready' → '/app/report'`, although the notification carries `report_id`). By Wednesday the user sees different numbers than the notification announced.
- **Compare is a bullet list inside a closed `<details>`** at the bottom of the page (`Compare.js`), with two `<select>`s of up to 26 options. The API already returns `by_value` deltas (importance and effort per value) and `status_changes`; the first is never drawn, the second only appears as sentences.
- **The history chart is mouse-only**: the crosshair and tooltip react to `onMouseMove`; there is no touch or keyboard handler (`ReportHistory.js`), and the fixed 640 × 240 view box keeps 96 px for end labels, which leaves little plot on a phone.

## Proposal

1. **Snapshot page `/app/report/:id`**: the report page in read-only mode, built from the stored `metrics` and `insights`: summary card, value cards, checklist, focus, wins, the AI recap stored on that snapshot, "How is this calculated?" with the snapshot's own `rules`. A banner says "Saved report from 7 Dec (weekly)" with **Previous / Next** and **Back to today's report**. No Hide, Fix or Mark-achieved buttons (it's the past); goal and value links stay when the entity still exists.
2. **Everything that names a saved report links to it**: chart points and table rows in history, both sides of a comparison, the `report.ready` and AI-recap notifications, the weekly digest e-mail, the review's "Open the report" button.
3. **Compare becomes a view of its own** (`/app/report/compare?a=&b=`, the section on the report page turns into a link to it):
   - two big scores with the delta between them, follow-through the same way;
   - **one dumbbell row per value**: importance share and effort share, before → after, with the status chip change ("Needs attention → Aligned"); values added or removed are marked;
   - what changed as chips with names: goals achieved, added, removed, targets added;
   - the reasons (`/reports/why`) below, as today;
   - pickers replaced by a list of saved reports (date, trigger, score) with "compare with previous" as the default action; the pair stays in the URL.
4. **History chart for fingers and keys**: pointer events instead of mouse events (tap or drag to move the crosshair), points focusable with ← → and Enter to open the snapshot; under 576 px the end labels move into the legend so the plot uses the full width; a range switch (3 months · 6 months · all within the plan).
5. **Snapshots keep goal titles** from now on (`store.GOAL_FIELDS` has no `title` today), so an old report can still name a goal that was later renamed, archived or deleted. Older snapshots fall back to the live goal, then to "a goal that no longer exists".

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `getReportSnapshotAPICall` in `report.api.js`; 404 (hidden by retention, deleted, someone else's) → friendly "This report is no longer available" with a link to history
- [x] `ReportPage` split so the live page and the snapshot page share the cards (no second copy of the layout; CSS budget checked): cards take `readOnly`; `SummaryCard` / `NextSteps` exported
- [x] Snapshot insights are shown as stored (dismissals are a live-report concept); `algorithm_version` differing from the current one shows the existing "rules changed" note
- [x] `store.compact` adds goal `title`; `summary()` unchanged; snapshot size re-measured (the 20 KB test still passes with titles); no migration of old snapshots (fallback: live goal, then "a goal that no longer exists")
- [x] `compare.diff` adds per-value `title`, `before` / `after` `{importance, effort, status}` (values on one side only included) and `goal_titles`, so the compare page needs no second request
- [x] Compare stays behind `reports.compare`; the snapshot page follows the retention limits (`VISIBLE`) and needs no new entitlement
- [x] Notification links carry `report_id` (`report.ready`, AI recap); an expired one lands on the "no longer available" state. Digest e-mail: N/A (no per-line links)
- [x] Charts: text alternative (`aria-label` + the numbers table), no colour-only meaning (hollow vs filled dot + numbers), print stylesheet covers both new pages
- [x] Route titles, `routeTitles.js`, web-vitals route group (`report`) unchanged (`/app/report/*` already maps to `report`)
- [x] Analytics events `report_snapshot_opened {source}` and `report_compare_opened` (no ids, no scores)
- [x] Security: detail endpoint scoped by `user_id` + `VISIBLE` (someone else's id → 404, hidden → 404, tested); detail leaves out actions and check-ins; stored AI recap shown only while the user has AI on

## Outputs

- Routes `/app/report/:id` and `/app/report/compare`; shared read-only report cards; dumbbell component
- `compact()` with goal titles; `diff()` with per-value status
- Tests: store/compare unit tests, vitest for the snapshot page and the dumbbell, Playwright (open from history, from the notification, keyboard on the chart, phone viewport), visual baselines

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [RI-003](Items/RI-003-phone-layout-order-section-nav.md) | On a phone the value cards come after the long checklist; no way to jump between sections | Should | ⬜ Open |
| [RI-005](Items/RI-005-share-report-read-only.md) | Share one saved report read-only (coach, partner, therapist) | Could | ⬜ Open |

## Summary

Saved reports open at `/app/report/:id` (read-only, built from the snapshot alone, previous / next, "Today's report");
history chart works with touch (pointer events) and keyboard (slider: ← → Home End, Enter opens), every table row
links to its report and to a comparison with the one before; compare is a page (`/app/report/compare?a=&b=`) with
before → after headlines, one dumbbell row per value with status chips, named changes and the reasons; the
notifications and the finished review open the exact report. Backend: goal titles in snapshots, detail with names and
neighbours, `diff()` with per-value before/after and goal titles.

## Acceptance criteria

- [ ] From the history chart, the table, a comparison and the "report is ready" notification the user reaches the exact saved report, on desktop and on a 375 px phone
- [ ] A saved report shows the same numbers a week later, after the user edited or deleted goals
- [ ] Comparing two reports shows, per value, where importance and effort were and where they are now, without reading a list of sentences
- [ ] The history chart can be explored by touch and by keyboard alone
