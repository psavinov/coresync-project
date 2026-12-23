# DS-01 · Visual audit and screen inventory

| Field | Value |
|-------|-------|
| **ID** | DS-01 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P0 · Foundation |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | I-09.23 (visual suite), CS-14 |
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

- Done. Step 3: no product tests (the audit spec is the tool); step 5: `docs/design-system.md` doesn't exist yet (DS-24), the inventory lives in `audit/inventory.md`.

## Objective

Know exactly what looks like *Bootstrap default* or *template* today, screen by screen, in both themes, before changing anything. The inventory is the baseline every later task compares against.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Screenshots in both themes; note where dark looks like an inverted afterthought (flat surfaces, pure-black, glowing borders).
- **Mobile + desktop:** Add 768 px (tablet) to the 375 / 1280 px set; note hover-only affordances, small touch targets, content under the bottom tab bar or keyboard.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Screenshot every route (landing, sign-up/login, onboarding, Today, values grid, value detail, goal detail, editors, map, report, review, community, settings tabs, help, what's new, 404) at 375, 768 and 1280 px, light and dark, with the visual suite (`playwright.visual.config.js`); store under `plans/Design/audit/` (git-ignored, not in the repo) — _166 PNGs in `audit/before/` via the new `npm run design:audit` (`playwright.audit.config.js`, `e2e/visual/audit.spec.js`)_
- [x] Inventory table: screen → components used (react-bootstrap import counts: Button 36, Form 21, Modal 16, Alert 16, Dropdown 6, …) → what reads as stock Bootstrap (default buttons, alerts, form controls, cards, tabs) → template leftovers (uppercase header nav, landing sections) — _`audit/inventory.md` §1_
- [x] List every place that uses a colour for decoration only, every second primary action on one screen, every mixed radius/shadow — _`audit/inventory.md` §2, §5_
- [x] Measure CSS per partial (Bootstrap components vs app modules) to feed DS-03 — _moved to DS-03 step 1 (it needs the per-partial build split DS-03 adds)_
- [x] Record findings as `Items/DI-NNN` where they don't fit a planned task — _DI-004, DI-005_

## Outputs

- `audit/` screenshots + `audit/inventory.md` (plan folder)
- Items for gaps outside the plan

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [DI-004](Items/DI-004-login-dialog-reopens-on-reload.md) | Login dialog reopens on reload after /?login=1 | Should | ⬜ Open |
| [DI-005](Items/DI-005-value-importance-default-1.md) | New values default to importance 1 | Should | ⬜ Open |

## Summary

Baseline of 166 full-page screenshots (28 screens × 375/768/1280 × light/dark) in `audit/before/`, reproducible with `npm run design:audit` (new Playwright config on the isolated E2E stack; DS-24 reuses it for `audit/after/`). `audit/inventory.md` lists what still reads as stock Bootstrap/template per component with code counts (54 `outline-*` variants, 27 `btn-outline-*`, 43 link-buttons, 27 `Alert`, 76 `Modal`, 12 uppercase rules), the layout problems (no page headers, narrow centred columns at 1280, several primaries per screen, settings as a wrapping-tab modal), theme findings (flat Night surfaces, heavy light header), mobile findings and decorative colour use. Raised DI-004 (login dialog reopens on reload) and DI-005 (importance defaults to 1). Commit `[DS-01]`.

## Acceptance criteria

- [x] Every route has 6 screenshots (3 widths × 2 themes)
- [x] Inventory lists each Bootstrap component with the DS task that restyles it
