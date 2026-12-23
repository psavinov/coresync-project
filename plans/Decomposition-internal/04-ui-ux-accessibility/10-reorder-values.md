# I-04.10 · Reorder values (drag + keyboard alternative)

| Field | Value |
|-------|-------|
| **ID** | I-04.10 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.07 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #2, §4.5 #15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add `position` to values (migration) and a reorder endpoint
- [x] 2. Drag-and-drop on desktop; Move up/down menu items (WCAG 2.5.7)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. BE: `values.position` (migration **0026** back-fills per user by importance then title, index user_id+position; next **0027**); new values get the next position (last); `GET /values` sorts by position, weight, title; `PUT /users/<id>/values/order {ids}` sets 0…n-1 and must list exactly the active values (else 400 / 409 `STALE_ORDER`, nothing half-applied). Tests `backend/test/test_value_order.py`.
- FE: `CanvasContext.sortValues` (position, then importance — replaces FE-14's importance-only sort; changing importance no longer moves a card) and optimistic `reorderValues` (rolls back on error). Values grid: "Move up / Move down" in each card's ⋯ menu (WCAG 2.5.7 alternative) and HTML5 drag-and-drop on cards with a dashed drop target; the result is announced in a polite live region ("Moved Family to position 2 of 5."). Sidebar follows the same order. Drag not tried by hand.

## Value

Users arrange values in the order that matters to them; keyboard users get Move up/down.

## Acceptance criteria

- [x] Order persists and is identical across devices

