# B-115 · Values and goals can only be reordered one step at a time from the actions menu; no drag-and-drop

| Field | Value |
|-------|-------|
| **ID** | B-115 |
| **Type** | Bug (UX) |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`canvas/useSortableGrid.js`, `ValuesGrid`, `GoalTree`, `CanvasContext`); Backend (`goal_controller`, migration 0064) |
| **Found in** | /app/values and /app/values/:id, web and mobile |
| **Related tasks** | I-04.10, I-04.08 |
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

Values could only be moved up or down one place at a time with the card's actions menu, on web and mobile. Goals had no order at all (always oldest first). Both should be reorderable by dragging a handle; for goals the handle sits to the left of the goal name.

## Analysis

- The value grid used HTML5 `draggable` on the whole card: no touch support, no visible handle, no auto-scroll.
- Goals had no `position` and no order endpoint; the list API sorts by creation date (cursor paging).

## Fix

- `useSortableGrid(ids, onMove)`: Pointer Events drag by a grip handle (mouse, touch, pen), 4 px slop so a tap isn't a drag, `touch-action: none` on the handle only (the page still scrolls elsewhere), the dragged card follows the pointer and the rest reorder live, edge auto-scroll, Escape cancels, arrow keys on the handle move one place. Slots are measured once at drag start (scroll-adjusted) so the target can't flip as the preview moves cards.
- Values: grip (⠿) before the title on each card; saves through the existing `PUT /values/order`.
- Goals: `goals.position` among siblings (same value, same parent goal); new goals go last; migration 0064 numbers existing goals by creation date; `PUT /users/<id>/goals/order {value_id, parent_goal_id, ids}` (409 STALE_ORDER if the group changed). The tree sorts siblings by position; each sibling list is sortable with a grip left of the goal name; a dragged goal carries its sub-goals. With "Hide achieved" on, hidden siblings keep their slots.
- Optimistic in both; a failure restores the old order and shows a toast. Moves are announced to screen readers.

Checked in Chromium with mocked APIs: mouse drag at 1280 px and real touch drag at 390 px, values and goals.

## Acceptance criteria

- [x] Values and goals reorder by dragging the handle with mouse and touch; arrow keys move one place.
- [x] Goal order persists per sibling group; stale lists refused.
- [x] `valuesGrid.test.js`, `goalTree.test.js` "[B-115] …"; `backend/test/test_goal_order.py`.
