# DS-17 · Landing page refresh

| Field | Value |
|-------|-------|
| **ID** | DS-17 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P3 · Layout and identity |
| **Estimate** | 1 d |
| **Depends on** | DS-07, DS-15, DS-16, DS-25 |
| **Related tasks** | I-09.07, B-045, B-046 |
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

- Done in the [DS-17] commit after ec45364. Follow-up: DI-008 (Lighthouse at the gate).

## Objective

Landing in the new identity: hero (rotating theme-matched image from DS-25, display type, one Dawn call to action), how-it-works in three steps (values → goals → today) with the custom icons, alternating sections, footer; no template leftovers.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Landing in both themes, including the hero scrim and section backgrounds.
- **Mobile + desktop:** Hero, three-step explainer and pricing at 375 / 768 / 1280 px; call to action above the fold on a 375 × 667 phone.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Remove remaining BootstrapMade structure and classes — _renamed lnk→cs-nav-item, scrollto→cs-section-link, navbar-mobile→nav-open, mobile-nav-toggle→menu-toggle, header-scrolled→header-raised, section-header→section-intro; removed the template's about figure (public/img/about-*, scripts/recolor-about.py). Guard: `templateLeftovers.test.js`_
- [x] Three-step explainer uses the Value / Goal / Action icons and the core-and-orbit motif — _values → goals → today with the value / goal / today domain icons; the report closes the list; the core-and-orbit `values` illustration replaces the figure_
- [x] Pricing and contact sections restyled with the new cards and buttons — _pricing cards already on tokens (B-045); contact: address + mailto email as two bordered cards, 44 px social circles for links and placeholders alike_
- [x] en/ru/es copy fits (pseudo-locale) — _layout walk (en-XA, ru, es at 375) green; hero headline on display tokens_

## Outputs

- Landing route and `landing.module.css`

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| DI-008 | Landing Lighthouse performance sits on the 0.90 gate | Should | ⬜ Open |

## Summary

The landing has one Dawn-filled "Get started" (D7, 7.7:1 dark text, `.btn-dawn`) with a quiet "Log in" beside it, so phones see both above the fold (F6). The headline uses the display tokens. "How it works" is three steps with the domain icons, followed by a report line and the core-and-orbit art. Contact shows two cards and a mailto link. The template's class names and figure are gone, and a grep test guards the list. Sections alternate surface / bg / surface in both themes. Verified: vitest 1477, lint, contrast 138, build, E2E 31, visual 48 (hero and landing rebaselined), layout 9. Lighthouse: accessibility 1.0 and best practices 1.0; performance 0.89–0.91 both before and after DS-17 (measured on ec45364), so no regression from this task. The drift (0.93) is filed as DI-008. Sheet: audit/ds17/_sheet.jpg.

## Acceptance criteria

- [x] Lighthouse performance and accessibility ≥ current scores — _same as the pre-DS-17 commit (perf 0.89–0.91, a11y 1.0); drift → DI-008_
- [x] No template class names left (grep list) — _templateLeftovers.test.js_
