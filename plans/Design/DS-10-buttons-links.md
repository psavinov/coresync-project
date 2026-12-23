# DS-10 · Buttons, links and icon buttons

| Field | Value |
|-------|-------|
| **ID** | DS-10 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 0.75 d |
| **Depends on** | DS-08, DS-09 |
| **Related tasks** | I-04.20 |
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

- Done, commit cd4eb63. Decisions: (1) the variants live on Bootstrap's .btn-* classes, driven by --bs-btn-* vars that read tokens, so react-bootstrap's `variant` prop maps 1:1 and one rule serves both themes (the dark-only overrides are gone); (2) mapping: outline-secondary / filled grey secondary / light → ghost (all were Close / Cancel / Skip / toolbar actions); outline-primary → secondary (tinted); outline-danger → new ghost-danger (destructive actions in lists, which the spec's 5 variants didn't cover); (3) btn-link stays for inline text actions (p-0, in sentences); standalone link-buttons (Skip, Back, Cancel, Later, Hide, Not now) became ghost; (4) header Log in = ghost on the dark band, Sign up = primary, 44 px touch target; hero Get started = primary lg; (5) repeated row CTAs on the report (insights, checklist Fix, review Achieved) are secondary, so each screen keeps one primary; the landing page is the listed exception. Also found: a header nav rule painted the Night Sign up text white on light blue (2.4:1), fixed by scoping it to nav links.

## Objective

Own button system (primary, secondary-tinted, ghost, danger, icon-only; 32/40/48 px; loading) and link styles; replace outline-* and ad-hoc button classes across the app.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** All variants and states (hover, active, focus, disabled, loading) in both themes.
- **Mobile + desktop:** Hit area ≥ 44 × 44 px on touch even for the 32 px small button (padding or `::after` extension); hover styles only under `@media (hover: hover)`; full-width primary buttons in mobile sticky footers.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Sass/Module styles; one `Button` usage pattern (react-bootstrap `variant` mapped to the new variants) — _vendor.css button section (token-driven --bs-btn-* per variant, heights 32/40/48 via min-height, .btn-icon square, aria-pressed ghost state); `components/common/Button.js` = react-bootstrap Button + `loading` / `softDisabled`; the editors', Settings' and Sign-up Save buttons use it_
- [x] Replace `btn-outline-*`, `btn-link` used as buttons, `.btn-top` header buttons, custom one-off button classes — _codemod over 45 files (~95 usages, list above in decision 2); 14 standalone btn-link → ghost; header .btn-top restyled (ghost + primary); hero CTA → btn-primary btn-lg; guard test: no btn-outline / outline-* variant left in src_
- [x] Loading state with spinner + `aria-busy`; disabled vs `aria-disabled` rule — _spinner (aria-hidden) + aria-busy + aria-disabled (keeps focus, clicks swallowed); rule written in Button.js: `disabled` when unavailable without explanation, `aria-disabled` while busy or when a reason is shown_
- [x] Focus ring from tokens on every variant, both themes — _base.css `.btn:focus-visible` uses --cs-focus-ring for every variant, both themes (test asserts)_

## Outputs

- Button and link styles; codemod/grep list of replaced usages

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Own button system on Bootstrap's classes: primary, secondary (tinted Core 100 / Core 900), ghost, danger, ghost-danger and link, at sm 32 / md 40 / lg 48 px, plus icon-only. Every variant reads tokens, so one rule serves Daylight and Night. All outline buttons and filled-grey Close/Cancel buttons were migrated (45 files). Standalone link-buttons became ghost; inline text actions stay links. A `Button` wrapper adds the loading state (spinner, aria-busy, aria-disabled keeps focus). The screens suite now asserts one primary button per screen (landing excepted). Header Sign up is primary and Log in ghost, both 44 px. Before/after: `audit/ds10/`.

## Acceptance criteria

- [x] No `btn-outline-` left in `src/` — _guarded by button.test.js_
- [x] One primary button per screen in the DS-01 inventory screens (exceptions listed) — _asserted in e2e/visual/screens.spec.js; exception: landing (header Sign up + hero CTA + pricing cards)_
