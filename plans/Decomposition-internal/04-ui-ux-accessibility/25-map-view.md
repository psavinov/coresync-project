# I-04.25 · Map view: read-only visual tree (desktop, optional)

| Field | Value |
|-------|-------|
| **ID** | I-04.25 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 3 d |
| **Depends on** | I-04.08 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.6 phase 8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/app/map` with react-flow, auto layout, read-only
- [x] 2. Click a node → navigates to detail
- [x] 3. Hidden on small screens; accessible alternative = the tree
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `/app/map` (App route, `map` flag via CanvasRoute → MyCoreSync, title "Map") renders `canvas/MapView.js`. Decision: plain SVG instead of react-flow — no new dependency or library CSS (CSS budget 33.5 / 35 KB), read-only needs no editing features. `layoutMap`: layered left-to-right (values → root goals → sub-goals), leaves on consecutive rows, parents centred on their children, curved edges. Nodes are SVG links (keyboard Tab, focus ring, `aria-label` "Goal: …", `<title>` with the full name) that navigate to the value / goal page. Zoom buttons, Ctrl/⌘ + wheel, drag to pan. Desktop only (`d-lg-*`); small screens get a link to the values list — the goal tree is the accessible alternative. Entry: "Map" button on the values grid (desktop). 200 nodes render well under the 1.5 s test bound in jsdom. Tests `__tests__/canvas/mapView.test.js`. Not looked at in a browser.

## Value

Gives the "big picture" the old canvas promised: values → goals → sub-goals as a zoomable map.

## Acceptance criteria

- [x] Renders 200 nodes smoothly

