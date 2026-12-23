# DS-03 · CSS budget headroom before the redesign

| Field | Value |
|-------|-------|
| **ID** | DS-03 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P0 · Foundation |
| **Estimate** | 0.5 d |
| **Depends on** | DS-01 |
| **Related tasks** | I-09.24 (budget), CS-14, CS-04 |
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

- Done in one commit; step 5: no `docs/design-system.md` yet (DS-24), the change is documented in `bootstrap.scss` comments.

## Objective

App CSS is at 35.0 / 35.0 KB gzip (the build failed on 6 bytes). Free ≥ 4 KB before new component styles land, without raising the budget.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** The dark token block and dark-only overrides are counted in the per-partial table; nothing dark-specific is removed as "unused".
- **Mobile + desktop:** Media-query blocks for small screens are counted; none removed without checking 375 px screenshots.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Per-partial gzip table (Bootstrap partials, utilities, app modules, landing) from the DS-01 measurement — _Bootstrap was 24.1 KB of the 30.1 KB main CSS: utilities 5.6 · forms 3.2 · root 1.8 · buttons 1.7 · grid 1.5 · list-group 1.2 · tables 1.1 · helpers 1.0 · dropdown 0.9 · modal 0.8 · rest < 0.7 each_
- [x] Drop Bootstrap partials the app no longer renders (e.g. `list-group`, `progress`, `table` if replaced, unused utility families) and dead module rules (scan for module classes never referenced, like the `.mobile-personal-menu` rule removed) — _responsive utility variants only for the 5 families used at a breakpoint and only at `lg` (own copy of `utilities/api`), 4 of 12 helper files, `$grid-row-columns: 2`; 751 unused classes gone, none referenced in `src/` (checked by diffing compiled classes against code tokens). Module-rule scan: the only dead rule (`.mobile-personal-menu`) was removed earlier today (677b25c). `list-group`/`progress`/`tables` stay until DS-12 replaces their 3 users_
- [x] Move landing-only styles into the lazily loaded landing chunk if any still sit in the main CSS — _N/A: landing CSS is already its own lazy chunk (`Landing-*.css`, 1.4 KB)_
- [x] Add a one-line headroom report to `check-budget.mjs` output (`35.0 KB budget, 4.2 KB free`) — _`headroom: CSS 4.1 KB · fonts 29.2 KB · initial JS 65.6 KB` (exported `headroom()`, unit test)_
- [x] If < 4 KB can be freed: open an item proposing a new budget with the numbers (owner decides) — _N/A: 4.1 KB freed_

## Outputs

- Smaller main CSS
- Budget report shows headroom

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [DI-002](Items/DI-002-css-budget-at-limit.md) | App CSS has no headroom for the redesign | Must | ✅ Done |

## Summary

App CSS 35.0 → **30.9 KB gzip** (4.1 KB headroom) with no visual change. `bootstrap.scss` now generates responsive utilities only for display, flex-direction, order, margin-start and padding-end, and only at `lg` (a commented copy of Bootstrap 5.3.9's `utilities/api`; re-check on a Bootstrap update), imports 4 of 12 helpers, and limits `row-cols-*` to 2. `check-budget.mjs` prints a headroom line after every build. Verified: 751 removed classes, none used in `src/`; visual suite 24/24 and layout green; stylelint and 1 347 unit tests green. Commit `[DS-03]`.

## Acceptance criteria

- [x] App CSS ≤ 31 KB gzip, or an owner-approved budget item — _30.9 KB (31 684 B)_
- [x] No visual change (visual suite green without updates) — _24/24 projects, 72 baselines + axe contrast; layout 375 px green; 1 347 unit tests green_
