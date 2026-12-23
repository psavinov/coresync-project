# I-04.21 · Accessibility lint and component checks

| Field | Value |
|-------|-------|
| **ID** | I-04.21 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 Tooling |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Enable `eslint-plugin-jsx-a11y` strict (+ `control-has-associated-label`)
- [x] 2. Add `vitest-axe` assertions to key component tests (axe-core directly via `test-utils/axe.js`, no extra package)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `.eslintrc.cjs` extends `plugin:jsx-a11y/strict` and adds `control-has-associated-label` (depth 3). Fixed: autoFocus → `data-autofocus` (DialogShell/EditorSurface focus it on open; the forgot-password form focuses its own field), toast pause handlers via native listeners, value card title is the keyboard way to select (`role=button`, `aria-pressed`; whole-card click kept as a documented pointer shortcut).
- axe (`test-utils/axe.js` → `axeViolations(node)`, color-contrast + region off in jsdom) runs on landing, login/sign-up, values grid + shell, a value's goals, value/goal editor drawers, report, settings (`__tests__/routes/axeFull.test.js`). Real findings fixed: non-`<li>` children in the header `<ul>` (log-in/sign-up dialogs moved out), icon-only buttons without names (goal-card reminder buttons, report PDF, settings location), editor fields without labels (value/goal title, weight ranges, target textareas, deadline, catalogue typeahead, radio labels), empty actions table header.
- Next a11y layer: I-04.22 runs axe with real layout/colours in Playwright; I-04.12 finishes inline validation.

## Value

Common accessibility mistakes are caught while coding.

## Acceptance criteria

- [x] Lint and tests fail on a missing label (designLint.test.js + axe control test)

