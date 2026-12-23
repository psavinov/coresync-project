# B-091 · A link to a deleted goal opens a blank page

| Field | Value |
|-------|-------|
| **ID** | B-091 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · canvas routes |
| **Found in** | testplans 23 ERR-005, `/app/goals/<deleted id>` |
| **Related tasks** | I-04.01 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced by ERR-005 (`.results/22-24-ERR-005-…/test-failed-1.png`); filed.

## Description

Opening a saved or shared address of a goal that was deleted (or a value, or a mistyped id) shows the shell and
sidebar with an empty main area: no message, no way back.

## Steps to reproduce

1. Copy a goal's address; delete the goal; open the address.

## Expected

"We couldn't find that. It may have been deleted." with a link back to Values (or the value page).

## Actual

Empty main area.

## Analysis

`canvas/MyCoreSync.js` shows a skeleton while goals load (`routeGoalId && !routeGoal && !loaded.goals`), then
renders nothing when the goal isn't in the list. Same for `routeValueId`. Add a not-found state there.

## Fix

`canvas/MyCoreSync.js`: once loaded, a missing routed value or goal shows "We couldn't find that. It may have been deleted." with "Back to Values". Routing unit test; ERR-005 passes.

- Fixed on request.

## Acceptance criteria

- [x] ERR-005 passes for a deleted goal and an unknown value id.
