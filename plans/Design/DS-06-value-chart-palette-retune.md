# DS-06 · Value palette and chart series retune

| Field | Value |
|-------|-------|
| **ID** | DS-06 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P1 · Tokens |
| **Estimate** | 0.5 d |
| **Depends on** | DS-04, DS-05 |
| **Related tasks** | I-09.03, I-09.17, plans/02 charts |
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

- Done, commit 2875053. Decision: the 12 stored swatch hexes stay unchanged (no data migration, existing values keep their exact colour); only their per-theme accents and the chart series moved.

## Objective

Keep the 12 value swatches and 8 chart series structure but shift hues/lightness so they sit with Core/Dawn/Sync and stay ≥ 3:1 as accents on both surfaces.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Per-theme accents for every swatch and chart series.
- **Mobile + desktop:** Charts and legends readable at 375 px (labels not overlapping, series distinguishable on a small phone in sunlight: no two adjacent series differ only in lightness).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `palette.js` / `valuePalette.js` values updated; stored user colours keep working (mapping by name, custom hex untouched) — _swatch hexes kept (stored colours unaffected); Emerald/Teal light accents darkened to pass 3:1 on surface-2; accents computed against the Night v2 surface; neutral fallback = Ink tones_
- [x] Chart series: colour-blind-safe order rechecked (deuteranopia/protanopia simulation) — _Machado CVD simulation: old series 2/5 were ΔE 0.001 apart for deuteranopes; new set min ΔE 0.028 (light) / 0.036 (Night) across normal + deut/prot/trit; `audit/ds06/palette-cvd.png`_
- [x] Unit tests for per-theme accent contrast updated — _palette accents on page/surface/surface-2 in both themes; new `chartSeries.test.js` (3:1 + CVD separation)_

## Outputs

- Updated palettes and tests

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Chart series were retuned so no two collapse for colour-blind users: before, series 2 and 5 were indistinguishable under deuteranopia (ΔE 0.001); now the minimum separation is 0.028 in light and 0.036 in Night, with every series ≥ 3:1 on all surfaces. A test with Machado CVD matrices guards this. The order is Core, vermillion, Sync, magenta, olive, ink, indigo, rose. Value swatches keep their stored hex values (no migration). Accents are now checked against page, surface and surface-2 in both themes, and Emerald and Teal got darker light accents to pass. Sheet: `audit/ds06/palette-cvd.png`.

## Acceptance criteria

- [x] Every swatch accent ≥ 3:1 on light and dark surfaces
- [x] Existing users' values look the same or closer to the new palette, never unreadable — _stored hexes unchanged; only 2 light accents slightly darker_
