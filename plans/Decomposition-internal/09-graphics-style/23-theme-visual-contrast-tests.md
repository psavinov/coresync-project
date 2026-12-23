# I-09.23 · Visual regression and axe contrast in both themes

| Field | Value |
|-------|-------|
| **ID** | I-09.23 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-09.20, I-01.20 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Extend Playwright screenshots to light/dark × en/ru/es × 375/1280
- [x] 2. axe colour-contrast in both themes (0 violations)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `playwright.visual.config.js` now has a theme dimension (`colorScheme` + account `theme`): light projects keep `<lang>-<width>`, dark are `<lang>-<width>-dark` (36 new baselines). `e2e/visual/screens.spec.js` runs axe `color-contrast` only (iframe excluded) after every screenshot and fails on any violation; the full rule set stays in `e2e/tests/a11y.spec.js`. Layout walk stays light-only.
- Found and fixed on the first run: the profile name in the header was `--cs-primary` #1565C0 on the navy header in the light theme (2.36:1; a11y.spec didn't flag it). New token `--cs-link-inverse` #93C5FD (8.1:1 light, 11.2:1 dark; pair added to `check:contrast`).
- `npm run test:visual` 24 passed / 8 skipped (en-XA) in ≈ 35 s; `test:layout` 6 passed.

## Value

Contrast or layout regressions in light or dark mode are caught by local tests.

## Acceptance criteria

- [x] Suite passes locally

