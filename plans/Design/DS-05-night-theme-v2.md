# DS-05 · Night theme v2

| Field | Value |
|-------|-------|
| **ID** | DS-05 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P1 · Tokens |
| **Estimate** | 0.5 d |
| **Depends on** | DS-04 |
| **Related tasks** | I-09.16, I-09.23 |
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

- Done, commit de15b87.

## Objective

Dark theme values from `Design-System.md` §2.2 (Ink 950/900/800 surfaces, Core 400 primary with dark text), elevation by surface tone.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** The whole task.
- **Mobile + desktop:** `<meta name="theme-color">` per theme (`media="(prefers-color-scheme: …)"` + updated by the switcher) so the mobile browser bar and installed PWA status bar match; manifest `background_color` checked.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `[data-bs-theme="dark"]` block remapped; Bootstrap colour-mode variables follow — _§2.2 Night values; Bootstrap colour-mode + alert subtle variables (both themes) now follow the tokens; new `--cs-info-bg`, `--cs-success-bg`, `--cs-danger-bg` (12 % status over surface in Night)_
- [x] Shadows reduced; `--cs-surface-2` used for raised elements and inputs — _Night `--cs-shadow-sm: none`, md/lg only for floating layers; `--cs-surface-2` is Ink 800 (raised, hover; inputs follow in DS-11)_
- [x] Print stays light (existing `@media print` block) — _unchanged `@media print` block; tokens still `@media screen` only_
- [x] Contrast check runs both themes — _134 pairs incl. new alert pairs_

## Outputs

- `tokens.css` dark block

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Night v2: page Ink 950 `#0B111C`, surface Ink 900, raised Ink 800, text `#E6EAF0`, primary Core 400 `#6EA8FF` with dark text, flatter shadows (elevation by surface tone). Alerts in both themes now use token tints with status-coloured text and a neutral hairline; the muddy-brown warning banner is fixed (DS-01 F18). Browser chrome: `theme-color` metas and ThemeContext use the new page colours, and the manifest `background_color` is `#F6F7F9`. 134 contrast pairs pass; unit tests 1347/1347; visual suite and axe green.

## Acceptance criteria

- [x] All §2.2 dark pairs pass
- [x] Dark visual snapshots updated and reviewed — _no baseline crossed the suite threshold (see DS-04 note); reviewed `audit/ds05/_before-after-*-dark.jpg`; axe contrast green_
