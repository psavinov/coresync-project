# DS-18 · Illustrations, loader and the core-and-orbit motif

| Field | Value |
|-------|-------|
| **ID** | DS-18 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P3 · Layout and identity |
| **Estimate** | 0.75 d |
| **Depends on** | DS-04, DS-05 |
| **Related tasks** | I-09.15 (illustrations), I-09.11 (custom icons) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit 8c1dd55. Decisions: (1) motif per screen: values = core + orbiting planets, goals = target rings + path, today = Dawn sun on the horizon, report = page with a score-dial arc, community = two overlapping orbits; one Dawn element each (unit-tested). (2) Loader replaces the Bootstrap spinner in the busy overlay and report loading; the in-button and login spinners stay Bootstrap (small, inside controls), so the spinner partial stays. (3) Dividers only between About / Pricing / Contact on the landing. (4) Forced colours: system colours (CanvasText / Highlight) for art, loader, divider.

## Objective

Redraw empty-state illustrations with the core-and-orbit motif in Core + one Dawn accent, a matching loader, and section dividers for the landing page; all themed through CSS variables.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Illustrations themed through tokens; checked in both themes and forced-colours mode.
- **Mobile + desktop:** Illustration sizes per breakpoint (≤ 96 px on mobile empty states); loader size on small screens.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Illustrations ≤ 5 KB each, `currentColor`/tokens only — _≤ 5 KB markup each (test), tokens + system colours only (test)_
- [x] Loader respects reduced motion (static ring) — _prefers-reduced-motion: no rotation, solid ring (test)_
- [x] Custom icons recoloured only via tokens; stroke 1.75 checked next to Lucide in the gallery — _unchanged: currentColor, CUSTOM_STROKE_WIDTH 1.75; shown next to Lucide in the gallery icon grid_

## Outputs

- `src/illustrations/*` updated, `Loader` component

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Empty-state art redrawn in the core-and-orbit motif. Each piece has a Core-blue centre, dotted orbits and exactly one Dawn accent, and themes via tokens. Forced-colours mode maps every part to system colours. A matching orbit loader replaces the Bootstrap spinner in overlays and the report; under reduced motion it is a still ring. Orbit dividers separate the landing sections. A new gallery section shows the art, loader and divider. Sheet: `audit/ds18/_sheet.jpg` (before, light, dark, forced colours).

## Acceptance criteria

- [x] Every illustration readable in both themes and forced-colours mode — _audit/ds18/_sheet.jpg_
