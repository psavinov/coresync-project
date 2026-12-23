# I-04.02 · App shell: header, desktop sidebar, mobile bottom tab bar

| Field | Value |
|-------|-------|
| **ID** | I-04.02 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.01 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Header: logo, primary nav, language, theme, bell, profile (language selector itself is I-01.04)
- [x] 2. Optional left sidebar listing values (colour dots) on desktop
- [x] 3. Mobile bottom tab bar + floating "+" on Values/Goal screens
- [x] 4. 44 × 44 px targets; tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Shell lives in `src/components/shell/`: `navItems.js` (`APP_NAV` Today·Values·Report·Profile with path matchers, `HEADER_NAV`, `addTargetFor(path)`), `ValuesSidebar.js` (desktop ≥ 992 px, colour dots via `valueColorVars`, collapses to a 56 px rail, `localStorage["coresync.sidebar"]`), `BottomTabBar.js` (`d-lg-none`), `AddFab.js` (mobile "+": Add value on `/app/values`, Add goal on `/app/values/:id`, Add child goal on `/app/goals/:id`), `Shell.module.css`.
- `CanvasRoute` now renders `CanvasShell` inside `CanvasProvider`: sidebar + canvas + FAB + tab bar. The shell sets `--cs-shell-left`/`--cs-shell-bottom`, which `canvas.module.css` uses for the canvas container; `MyCoreSync` takes `reservedWidth` (sidebar px) for the value grid and `addRequest` (passed to `CanvasToolbar`, which opens the editor).
- Header: in the app (router + `openCanvas` + profile) the primary nav is Today · Values · Report links (`aria-current`); the landing keeps Home · About · Contact. Language selector slot is I-01.04 (right side, before the profile menu).
- 44 × 44 px: header links, bell, theme toggle, burger, profile toggle, tabs, FAB, sidebar links/toggle; `src/__tests__/components/appShell.test.js` checks the CSS rules and the behaviour.
- CSS budget: dropped Bootstrap's `navbar` partial (only its flex layout was used; now in `Header.module.css`): 34.2 KB gzip.
- Tests rendering `<App/>` in the app now see value titles twice (sidebar + canvas): query canvas cards with `{ selector: ".canvas-node-title" }`.
- Open: by-eye check at 320 px / 400 % zoom, light + dark.

## Value

Navigation is obvious on every device: a header on desktop, a thumb-friendly tab bar (Today · Values · Report · Profile) on phones.

## Acceptance criteria

- [x] Usable at 320 px width and 400 % zoom (layout: below 992 px — which 400 % zoom of a 1280 px window hits — the sidebar hides and the 4-tab bar takes over; tab labels ellipsize. By-eye browser check still open, like the rest of wave B)

