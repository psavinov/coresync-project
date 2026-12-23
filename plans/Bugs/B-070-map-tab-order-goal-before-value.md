# B-070 · Map: Tab reaches each goal before its value

| Field | Value |
|-------|-------|
| **ID** | B-070 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · map (`canvas/` map view) |
| **Found in** | /app/map (MAP-004) |
| **Related tasks** | I-04.25 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. `layoutMap` pushes a node before placing its children (pre-order) and sets its y afterwards, so DOM/Tab order is value, its goals and sub-goals, next value; positions unchanged. Tests: mapView.test.js [B-070]; testplan MAP-001..005 (Value → Goal, Enter opens the goal) passes.


## Description

Keyboard order in the map is "Goal: Health goal" → "Value: Health" → "Goal: Family goal" → …, i.e. children before their parent.

## Steps to reproduce

1. Open the map for an account with values and goals.
2. Tab into the map and keep pressing Tab.

## Expected

Focus moves value first, then its goals ("Value: …", "Goal: …") (MAP-004).

## Actual

First item "Goal: Health goal", second "Value: Health" (DOM order of the links in `group "Map of your values and goals, 6 items"`).

## Analysis

Render (or `tabindex`-order) each value node before its goal nodes, e.g. sort nodes by tree order rather than by draw order.

## Acceptance criteria

- [x] Tab order is value, its goals, next value…
- [x] Enter on a goal still opens the goal page
