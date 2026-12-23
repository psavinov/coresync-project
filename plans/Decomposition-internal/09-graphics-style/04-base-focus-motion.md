# I-09.04 · Global focus ring, forced colours and reduced motion

| Field | Value |
|-------|-------|
| **ID** | I-09.04 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-09.01 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `base.css`: `:focus-visible` ring from `--cs-focus`; remove `outline:none` rules (`span.lnk`)
- [x] 2. `forced-colors` and `prefers-reduced-motion` blocks
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `frontend/coresync/src/styles/base.css` (imported after tokens in `src/index.js`): global `:focus-visible` (transparent 2px outline + `--cs-focus-ring` shadow), `:focus:not(:focus-visible)` clears it for mouse clicks, Bootstrap control overrides, `@media (forced-colors: active)` (Highlight outline, swatch borders, `forced-color-adjust: none` on swatches) and `@media (prefers-reduced-motion: reduce)` (kills animations/transitions/smooth scroll).
- Removed `outline: none` from `span.lnk:focus` in `public/css/style.css`; a test forbids `outline: none/0` in the app CSS. Bootstrap's own static CSS still has its focus rules until I-09.05.

## Value

Every interactive element shows a visible focus ring, and Windows high-contrast and reduced-motion users are respected.

## Acceptance criteria

- [x] Focus visible on value-coloured cards (ring = white inner + azure glow outside the card edge, so it sits on the page surface at ≥ 3:1; `src/__tests__/util/baseStyles.test.js`). Not yet checked by eye in a browser or in Windows high-contrast.

