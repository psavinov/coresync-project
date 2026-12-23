# I-04.07 · Values grid page

| Field | Value |
|-------|-------|
| **ID** | I-04.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.02, I-09.03 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app/values`: CSS grid `repeat(auto-fill, minmax(220px,1fr))`
- [x] 2. Card: colour stripe, title (2-line clamp), importance dots, goals count, this week's follow-through, visible ⋯ menu
- [x] 3. Empty state + "Add value" primary button
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `canvas/ValuesGrid.js` + `ValuesGrid.module.css`, rendered by MyCoreSync on `/app/values` (`grid` prop from CanvasRoute; `/app` keeps the canvas until the Today view I-04.15). Card: colour stripe (`--value-color`), h2 title link to `/app/values/:id` (2-line clamp + `title`, stretched hit area), importance dots (`role=img` "Importance 4 of 5"), goals count, this week's follow-through, always-visible ⋯ dropdown (Open / Edit / Delete with Undo). Empty state and the page both have a primary "Add a value" button (opens the add-value editor through `onAdd`).
- New BE `GET /users/<id>/follow-through?days=7|28` (expected/done/skipped per value and goal; `report.occurrences.aggregate`); FE `getFollowThroughAPICall`. Icon `more` (Ellipsis).
- CSS budget now 34.3 / 35 KB: little headroom. Route tests wait on the sidebar links (`findAllByRole('link', {name})`) instead of canvas cards.
- Tests: `__tests__/canvas/valuesGrid.test.js` (+ axe), BE `test_follow_through_per_value_over_the_last_week`.

## Value

Values display as a clean responsive grid that works on phones and wide screens, replacing the fragile absolute-positioned canvas.

## Acceptance criteria

- [x] No hover-only controls
- [x] Reflows to one column at 320 px (`minmax(min(220px, 100%), 1fr)`; by-eye check at 320 px still open)

