# I-04.20 · Reduced motion and header contrast

| Field | Value |
|-------|-------|
| **ID** | I-04.20 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.06 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 #4, #12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Respect `prefers-reduced-motion` for all animations
- [x] 2. Darker hero overlay / solid header after scroll; verify 4.5:1
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Motion: CSS already honoured `prefers-reduced-motion` (global override in `base.css` plus `[data-reveal]` showing content at once; EditorSurface animates only on `no-preference`). The gap was JS: `scrollIntoView({behavior: 'smooth'})` ignores CSS, so `ScrollContext` now uses `util/motion.js` `scrollBehavior()` (instant for reduced motion). No other JS animation exists.
- Contrast: worst case is white header/hero text over the photo scrim on a pure white part of the image. Light `--cs-overlay` 0.6 gave 4.70:1 (too thin), raised to 0.7 → 6.61:1; dark is 7.90:1. The scrolled header is already solid (`--cs-overlay-strong`). `scrimWorstCase()` in `styles/contrast.js`, checked by `npm run check:contrast` and `darkTokens.test.js`. Hero darkness not checked by eye.

## Value

Motion-sensitive users aren't hit with animations, and header text is always readable over the hero image.

## Acceptance criteria

- [x] Contrast check passes on the hero header

