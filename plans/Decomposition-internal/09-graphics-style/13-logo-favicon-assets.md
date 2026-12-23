# I-09.13 · Logo SVGs, favicon and PWA icons

| Field | Value |
|-------|-------|
| **ID** | I-09.13 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | — |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.5 Logo |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `logo.svg`, `logo-mono.svg` (currentColor), `mark.svg`
- [x] 2. `favicon.svg` with color-scheme query, apple-touch-icon, 192/512 + maskable
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `public/brand/logo.svg` (azure mark + navy wordmark), `logo-mono.svg` (`currentColor` only), `mark.svg` (figure + star). Hand-traced from `docs/FullBlueLogoOnTrans.png`; the wordmark is drawn as stroked paths (no font). A designer's master vector can replace the paths 1:1 (keep the viewBoxes 1600×528 / 512×512).
- `public/favicon.svg` (azure, lighter `#5CB8FF` under `prefers-color-scheme: dark`), `favicon.ico` (32 px PNG-in-ICO), `apple-touch-icon.png` 180, `icon-192/512.png`, `icon-maskable-192/512.png` (mark inside the 80 % safe zone). Regenerate with `node scripts/build-brand-icons.mjs` (needs `rsvg-convert`). Sources `brand/icon.svg`, `brand/icon-maskable.svg`.
- `manifest.json` rewritten (name, maskable icons, theme `#00508A`); `index.html` links favicon.svg + ico + apple-touch-icon, theme-color navy.
- `src/components/common/Logo.js`: `<Logo variant="full|mono">`; mono paints `logo-mono.svg` via CSS mask with `currentColor` (forced-colors → CanvasText). Header uses it; `public/img/new_logo*.png`, `logo192/512.png` removed. Tests: `brand.test.js`.
- Not checked by eye in a browser (header logo size 2.5 rem high).

## Value

Sharp logo on every screen, a dark-mode variant, and real app icons instead of the CRA defaults.

## Acceptance criteria

- [x] No CRA default icons left in `public/` (`brand.test.js` checks)

