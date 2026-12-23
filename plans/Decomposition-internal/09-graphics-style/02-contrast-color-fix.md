# I-09.02 · Fix `getContrastColor()` (higher-ratio rule)

| Field | Value |
|-------|-------|
| **ID** | I-09.02 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Compute both WCAG ratios and pick the larger
- [x] 2. Unit tests for the 12 palette swatches
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `frontend/coresync/src/util/colorUtil.js` — `getContrastColor()` compares WCAG ratios against `DARK_TEXT #111827` and `LIGHT_TEXT #ffffff` (shared maths in `src/styles/contrast.js`) and returns the higher; new `bestTextContrast()` for the custom-colour warning (I-09.03). Palette constants in `src/styles/palette.js` (`VALUE_PALETTE`, 12 swatches) for I-09.03.
- Dark text is now #111827 instead of #000000 (existing tests updated); e.g. #808080 and Coral now get dark text.

## Value

Text on value colours is always readable (today mid-tones get white text at 3.4:1).

## Acceptance criteria

- [x] Every palette swatch ≥ 4.5:1 with its text colour (`src/__tests__/util/contrastColor.test.js`)

