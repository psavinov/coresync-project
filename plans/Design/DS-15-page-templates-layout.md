# DS-15 · Page templates and layout principles applied

| Field | Value |
|-------|-------|
| **ID** | DS-15 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P3 · Layout and identity |
| **Estimate** | 1.5 d |
| **Depends on** | DS-10, DS-12, DS-14 |
| **Related tasks** | I-04.02, I-04.15 |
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

- Done in 22bef1c + 9973d4f (docs).

## Objective

Apply `Design-System.md` §5: page header (title, purpose line, primary action), app/editor/settings/marketing templates, grid, max widths, spacing rhythm, one primary action per screen.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Section/card separation still visible on Night (surface vs bg), checked per template.
- **Mobile + desktop:** Each template defined and screenshotted at 375 / 768 / 1280 px; primary action placement per breakpoint (header on desktop, FAB or sticky footer on mobile); settings list → detail on mobile.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `PageHeader` component; used on every app route — _`components/layout/PageHeader.js`; Today, Values, value, goal, Map, Report, Review, History, Community, Welcome. Guard test `pageHeader.test.js`_
- [x] Editors: one column ≤ 640 px, sticky footer — _EditorSurface body capped at 640 px; footer already sticky. Wizard: sticky step row below 992 px only (desktop sticky row covered choices, axe target-size)_
- [x] Go through the DS-01 inventory list of layout issues (double primary actions, mixed spacing, card-in-card) and close each — _F4 stepper ✅, F5 sticky row (phones) ✅, F8 page header ✅, F10 Delete into ⋯ + Edit as the main action ✅, F14 one primary on report ✅_
- [x] Before/after screenshots per route in the task summary — _audit/ds15/_sheet.jpg, _sheet2.jpg (after); before = audit/ds14 sheets_

## Outputs

- `PageHeader`, layout utilities; updated routes

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Added `PageHeader` (back link, visible h1 title, one-line purpose, actions) to every app page, with `PageHeadingLevel` so pages drop to h2 under the Settings dialog. One primary per screen: the floating + replaces the header primary on phones, only the top report step is primary, and goal Delete moved into a ⋯ menu. The onboarding stepper shows "Step n of 5" with a segmented bar and a sticky Next row below 992 px. Editor bodies are capped at 640 px. The report links moved into the header and no longer wrap. Decision: on desktop the wizard row isn't sticky, because it overlapped the radio choices (axe target-size). Verified: vitest 1465, lint, build (CSS headroom 1.5 KB), E2E 30, visual 48 (rebaselined: page headers), layout 6. Sheets: audit/ds15/_sheet*.jpg.

## Acceptance criteria

- [x] Every app route uses `PageHeader` — _settings is a dialog route (hidden h1 kept)_
- [x] DS-01 layout findings all closed or turned into items — _F4/F5/F8/F10/F14 closed; F6 → DS-17; F9/F11/F12 → DS-23_
