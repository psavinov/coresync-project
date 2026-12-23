# DS-14 · Dialogs, drawers, menus and navigation

| Field | Value |
|-------|-------|
| **ID** | DS-14 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 1 d |
| **Depends on** | DS-08, DS-09, DS-10 |
| **Related tasks** | I-04.02, I-04.11, I-04.24 |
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

- Done, commit 77a06f9. Decisions: (1) D8 applied: header = surface + hairline in both themes, text via a local --hdr-fg (white only in the transparent Night-hero state); scrolled state adds elevation 1. (2) Settings: Tab.Container + vertical Nav (still role=tablist/tab, so keyboard and tests unchanged); phones get list → detail with an 'All settings' back link; a bare /settings opens on the list (redirect carries `settingsList` state), deep links open their section; Save hidden on the list. (3) Pages use underline tabs (Community sections, Invites), pills became the segmented control (GoalEditor Details/Targets). (4) Settings dialog frame 2 px navy → hairline. (5) FAB/page-header primary-action placement left to DS-15 page templates.

## Objective

Dialogs/drawers/sheets (16 px radius, fixed footer: Cancel left, primary right), menus/popovers/tooltips (elevation 2), tabs and segmented controls, header, bottom tab bar and values sidebar in the new look.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Dialogs, menus and popovers use Night elevation tones; scrim strength per theme.
- **Mobile + desktop:** Editors as full-screen sheets on mobile (safe areas, sticky footer above the keyboard), drawers from 768 px; header collapses to the mobile sheet; bottom tab bar and FAB don't overlap content or toasts.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Header: sentence-case nav, active indicator, logo spacing; mobile sheet — _sentence case already (D5); active underline in primary; logo is a 44 px link in the header colour; mobile sheet unchanged_
- [x] Bottom tab bar and FAB aligned with the primary-action rule — _active tab = tinted pill behind the icon + weight (not colour alone); FAB unchanged; screen-level primary placement → DS-15_
- [x] Settings tabs → section nav (desktop) / list → detail (mobile) per `Design-System.md` §5.3 — _done as above; audit/ds14/_sheet3.jpg shows the phone list in both themes_
- [x] Focus trap / return tests still green — _E2E 28/28, layout 6/6, unit 1413 green (DialogShell focus trap/return untouched)_

## Outputs

- Overlay and navigation styles

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

The heavy navy app header is now surface-coloured with a hairline (D8), in both themes. It stays transparent with white text only over the Night hero. Settings gained a left section nav on desktop and list → detail on phones, with a back link. Pages use underline tabs; pills are the segmented control. Menus and popovers get elevation 2 and the 10 px radius. The active bottom tab has a tinted pill. A guard test checks every dialog footer is Cancel-left / primary-right; they all already were. Sheets: `audit/ds14/_sheet*.jpg`.

## Acceptance criteria

- [x] Every dialog footer follows Cancel-left / primary-right — _guard in overlaysNav.test.js_
- [x] Keyboard and screen-reader E2E tests green — _E2E 28/28 incl. a11y, layout 6/6_
