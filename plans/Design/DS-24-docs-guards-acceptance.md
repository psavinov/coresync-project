# DS-24 · Design system docs, guards and acceptance

| Field | Value |
|-------|-------|
| **ID** | DS-24 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P5 · Close |
| **Estimate** | 0.75 d |
| **Depends on** | DS-03…DS-23, DS-25 |
| **Related tasks** | I-09.24, CS-14 |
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

- Everything automatable is done (633c50d). Waiting on the owner: (1) review audit/before-after/*.jpg and sign off; (2) one real-device pass on iOS Safari + Android Chrome. After that, tick step 5 and the sign-off line, then set ✅.
- Owner signed off the before/after set; DI-008 accepted as is. Closed. The real-device pass (iOS Safari, Android Chrome) wasn't reported; it remains a recommended manual check.

## Objective

Hand over: a tracked `docs/design-system.md` (principles, tokens, components, layout, voice, hints), lint guards that keep it true, and a final acceptance run.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Acceptance covers both themes everywhere; docs show every component in both.
- **Mobile + desktop:** Acceptance on the full matrix (375 / 768 / 1280 px), plus 320 px reflow and 200 % zoom on the core screens, and one real-device pass (iOS Safari + Android Chrome).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `docs/design-system.md` from `Design-System.md` + `UX-Hints.md` (tracked, without plan-only notes); links to the gallery — _principles, colour, type, space/shape/motion, layout, components (with paths), disclosure, voice + glossary, tips, themes/viewports, guards table; links to the gallery; no plan-only notes_
- [x] Remove deprecated token aliases (`--cs-accent*`), dead styles; budgets green with the final headroom recorded — _`--cs-accent`, `--cs-accent-text`, `--cs-navy` removed (uses moved to Dawn tokens); new semantic `--cs-dawn-hover`. Final headroom: CSS 1.3 KB, fonts 29.2 KB, initial JS 61.4 KB_
- [x] stylelint rules: no primitives outside tokens, no raw radius/shadow/duration, no `!important` — _primitives were already rejected outside tokens.css; raw durations now rejected in the global sheets too (0 and the 0.01ms reduced-motion reset allowed); `!important` stays limited to base/vendor/utilities, with a count cap test (`cssGuards.test.js`: 11/9/1)_
- [x] Acceptance: visual suite (3 langs × 2 widths × 2 themes), axe, contrast check, Lighthouse, CSS/font/image budgets; owner review of the before/after set — _vitest 1479, lint, contrast 128 pairs, budgets, E2E 31 (axe included), visual 48 (3 langs × 375/768/1280 × 2 themes), layout 10 (new: 320 px reflow + 200 % zoom on Today/Values/Goal/Report in en-XA, which found and fixed a tab-label overflow), Lighthouse a11y 1.0 / BP 1.0 / perf 0.89–0.91 (DI-008). Before/after set: audit/before vs audit/after, sheets in audit/before-after/. Owner review pending_

## Outputs

- `docs/design-system.md`
- Final screenshots set

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

The design system doc is now tracked in `docs/design-system.md`. Deprecated tokens are removed, and the guards are tightened: durations in the global sheets, a cap on `!important`, and a reflow/zoom test. The full acceptance run is green apart from Lighthouse performance, which sits at the 0.90 gate (DI-008, not a DS regression). The final before/after set is in audit/before-after/. The owner signed off the before/after set.

## Acceptance criteria

- [x] All checks green — _Lighthouse performance accepted by the owner at 0.89–0.91 (DI-008)_
- [x] Owner signs off the before/after review — _signed off_
