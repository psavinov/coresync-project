# B-116 · Goal target bar misplaced above the targets ladder and touching the cards

| Field | Value |
|-------|-------|
| **ID** | B-116 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Cosmetic |
| **Area** | Frontend (`components/progress/TargetBar.js`, `canvas/GoalDetail.module.css`) |
| **Found in** | /app/goals/:id, web and mobile, both themes |
| **Related tasks** | DS-12, I-04.09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The three-segment progress bar above the Minimum / Target / Stretch cards is misplaced on web and mobile, and sits flush against the cards (no space).

## Analysis

- The bar is capped at 24rem and left-aligned under a centred heading, while the ladder spans the column; its segments don't line up with the cards.
- The ladder's `auto-fit, minmax(180px, …)` gave 2 + 1 cards in the desktop column, under a bar of three.
- No margin between the bar and the ladder.

## Fix

- `TargetBar` takes a `className`; on the goal page the bar spans the ladder with the ladder's column gap (each segment over its card) and 4 px (`--cs-space-1`) below.
- The ladder is three across when at least 30rem wide, else one column: never 2 + 1.

Checked in Chromium at 1280 px and 390 px, light and dark: segment edges match the card edges on desktop; 4 px gap in both.

## Acceptance criteria

- [x] Bar aligned with the ladder; 4 px between bar and cards.
- [x] `progressChips.test.js` "[B-116] …".
