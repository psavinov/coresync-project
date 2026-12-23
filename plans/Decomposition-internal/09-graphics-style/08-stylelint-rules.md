# I-09.08 · stylelint: no hex outside tokens, no `!important`

| Field | Value |
|-------|-------|
| **ID** | I-09.08 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-09.07 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.6 Rules |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Config with `color-no-hex` (except tokens), `declaration-no-important`, `selector-max-specificity`
- [x] 2. ESLint rule banning hex in JSX inline styles
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `stylelint` + `postcss-scss`; `.stylelintrc.cjs` rules `color-no-hex` (except `tokens.css`, `bootstrap.scss`), `color-named: never`, `declaration-no-important` (except base/vendor/utilities), `selector-max-specificity 0,4,4` (`:global` ignored), `selector-max-id: 0`, duplicate-property and empty-block checks. `npm run lint` now runs ESLint then `lint:css` (CI already calls `npm run lint`).
- ESLint (`.eslintrc.cjs`): `no-restricted-syntax` bans hex literals / template parts inside JSX `style` attributes.
- All `!important`s removed from CSS Modules (was 20+): specificity fixes (header underline/mobile rules, `.canvas .canvas-container { top: 90px }`), duplicates removed, target/badge labels own their `border`/background instead of fighting the `border`/`bg-white` utilities (those utilities dropped from the JSX).
- Tests: `src/__tests__/lint/designLint.test.js` runs both linters on snippets (fails on new hex/named colour/!important/id/specificity, passes on tokens and value variables).
- Not checked by eye after the !important removal (header underline, goal target labels).

## Value

Keeps the design system clean automatically.

## Acceptance criteria

- [x] Lint fails on a new raw hex (stylelint `color-no-hex` + ESLint inline-style rule; tested)

