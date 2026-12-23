# I-09.03 · Curated 12-colour value palette + custom hex

| Field | Value |
|-------|-------|
| **ID** | I-09.03 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-09.02 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.3 Curated palette |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Picker: 12 swatches first, then "Custom colour" (hex input + picker)
- [x] 2. Live "Aa" preview and warning with nearest palette suggestion
- [x] 3. Use the colour as stripe/dot on neutral surfaces (`ColorDot` provided; adopted by the values grid in I-04.07; the legacy canvas cards keep their full-colour background)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `src/components/common/ColorPicker.js` replaces the react-colorful popover in `canvas/ValueEditor.js`: 12 swatches from `styles/palette.js` as a radio group (roving tabindex, arrow keys wrap and select), "Custom colour" disclosure with `HexColorPicker` + validated hex input (`aria-invalid`, ignores non-hex characters), live "Aa" preview using `getContrastColor`, and a warning (`role="alert"`) with a one-click nearest-swatch suggestion (`nearestPaletteColor`) when `bestTextContrast` < 4.5. Also exports `ColorDot`.
- New values still default to `#ffffff` (existing behaviour; nothing is checked). CSS: `.color-swatch`, `.color-preview` in `public/css/index.css` (old popover classes removed).

## Value

Users pick from good-looking, accessible colours, and get a warning if a custom colour would be unreadable.

## Acceptance criteria

- [x] Keyboard-operable picker; hex input validated (`src/__tests__/components/ColorPicker.test.js`)

