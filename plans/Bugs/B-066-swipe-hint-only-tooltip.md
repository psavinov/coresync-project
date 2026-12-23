# B-066 · Today: swipe hint is only a tooltip (never visible on phones) and replaces the item's name

| Field | Value |
|-------|-------|
| **ID** | B-066 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · Today (`canvas/TodayView.js`) |
| **Found in** | /app at 390 px with touch (TOD-012) |
| **Related tasks** | I-04.x |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. TodayView: `title` dropped from due items; one muted line above the list when `(pointer: coarse)` matches (JS matchMedia, no CSS: budget full). Tests: todayView.test.js [B-066]; testplan TOD-012 (touch context: hint once, items not named by it, swipe still works) passes on the E2E stack.


## Description

"Swipe right for Done, left for Skip" is set as the `title` of each due item, so touch users never see it, and screen readers announce the hint as the list item's name instead of the action.

## Steps to reproduce

1. Open Today in a 390 px window with touch emulation.
2. Inspect a due item (accessibility tree).

## Expected

The hint is shown once on touch devices (TOD-012); list items are named by their action.

## Actual

No visible hint; `listitem "Swipe right for Done, left for Skip"` for every item (`TodayView.js:65`).

## Analysis

Render a one-line visible hint above the list on coarse pointers; drop `title` from the `<li>`.

## Acceptance criteria

- [x] Hint visible on touch, hidden on desktop
- [x] Items no longer use the hint as their accessible name
