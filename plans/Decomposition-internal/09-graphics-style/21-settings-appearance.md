# I-09.21 · Settings › Appearance

| Field | Value |
|-------|-------|
| **ID** | I-09.21 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.20, I-05.16 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.4 #3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Radio group with three preview tiles
- [x] 2. "Reduce motion" toggle mirroring the OS setting
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** Settings › Appearance (`components/Settings.js` `AppearanceTab`): native radios in a fieldset/legend, each inside a preview tile; `ThemeMock` paints a mini card in a subtree with its own `data-bs-theme`, so tokens resolve to that theme (System shows light + dark side by side); choosing calls `useTheme().setPreference` (server sync as before). "Reduce motion": `util/motion.js` (`setReduceMotion`, `storedReduceMotion`, `applyStoredMotion` at start-up in `index.js`, `prefersReducedMotion` now also honours the app choice) sets `<html data-motion="reduce">`; base.css applies the same overrides as the media query. **Choices:** the toggle is per device (localStorage `coresync.motion`), not synced to the account; with the OS setting on, it shows on and locked. CSS budget unchanged (34.4 KB). Tests `appearanceTab.test.js` (roles, tiles, axe, toggle, OS lock, start-up).

## Value

A clear place to pick the theme with previews and a reduce-motion option.

## Acceptance criteria

- [x] Accessible radio group

