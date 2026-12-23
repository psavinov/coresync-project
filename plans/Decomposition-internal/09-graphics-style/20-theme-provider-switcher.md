# I-09.20 · ThemeProvider and header switcher

| Field | Value |
|-------|-------|
| **ID** | I-09.20 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-09.18, I-09.19 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.4 #2–3, §9.7.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ThemeProvider` + `useTheme()`: preference/resolved, live `matchMedia`, transition suppression
- [x] 2. localStorage + `storage` event sync; debounced PATCH when logged in; account wins on login
- [x] 3. Header switcher (sun/moon/monitor) with aria-label; mobile menu placement
- [x] 4. Vitest per §9.7.7
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `src/theme/ThemeContext.js` — `ThemeProvider` (inside `AuthProvider` in `App.js`) + `useTheme()` → `{preference, resolved, setPreference, syncError}`. Applies `data-bs-theme`/`data-theme-pref` on `<html>` in a layout effect, sets `meta[name=theme-color]` to the resolved `--cs-bg`, adds `.cs-theme-switching` (base.css: `transition: none`) for one tick on changes (not on first paint).
- Rules (§9.7.6): localStorage → else system; `system` follows `matchMedia` changes live (old `addListener` fallback, no matchMedia → light); `storage` event syncs tabs; signed in → `updateProfile(id, token, {theme})` debounced 500 ms (`PATCH_DEBOUNCE_MS`), failure keeps the local choice and sets `syncError` (shown in the menu); `profile.theme` wins on login/refresh and is cached locally, except while a PATCH is pending; logout leaves localStorage alone; sign-up sends `theme` (Signup uses `useTheme`).
- `src/theme/ThemeSwitcher.js`: react-bootstrap Dropdown, sun/moon/monitor icon toggle with `aria-label` "Theme: System (dark)" etc., `menuitemradio` items with checkmark. Rendered as a `<li>` in the header nav list, so on mobile it sits in the menu sheet (`Header.module.css` `.theme-item`). Icons `sun`, `moon`, `monitor`, `checkmark` added to the registry.
- Tests: `src/__tests__/theme/ThemeContext.test.js` (16, one or more per §9.7.6 row + transition suppression, theme-color, switcher a11y). Coverage 98.7 % lines / 92.8 % branches.
- Not checked by eye in a browser; dark-mode visuals of legacy screens may still need polish (I-09.23 visual/contrast tests). Settings › Appearance tiles are I-09.21.

## Value

Users choose Light, Dark or System from the header; it applies instantly, syncs across tabs and is restored on login.

## Acceptance criteria

- [x] Resolution rules table in §9.7.6 all covered by tests (`ThemeContext.test.js`)

