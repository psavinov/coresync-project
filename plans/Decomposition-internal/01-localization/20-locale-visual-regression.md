# I-01.20 · Playwright screenshots per locale (local)

| Field | Value |
|-------|-------|
| **ID** | I-01.20 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.15, I-01.16, I-12.15 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.5 #4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Playwright project per locale (en/ru/es) × viewport (375, 1280)
- [x] 2. Screens: Landing, Values/Canvas, Goal editor, Report, Settings
- [x] 3. Baseline screenshots committed; `npm run test:visual` compares
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `playwright.visual.config.js` (projects `<lang>-<width>` for en/ru/es/en-XA × 375/1280, SPA built with `VITE_PSEUDO=1`, same compose stack) + `e2e/visual/screens.spec.js`: landing (full page), values, value, goal editor (`?edit=targets`), report, settings for en/ru/es × 375/1280 = 36 baselines in `e2e/visual/__screenshots__/` (2.8 MB, macOS Chrome). Users are verified through the API so the email banner doesn't show; email inputs, iframes (Contact map) and `<time>` are masked. `npm run test:visual` compares (stable over 2 reruns, ≈ 20 s), `npm run test:visual:update` rewrites. Shared helpers `e2e/visual/screens.js` (also used by the I-01.19 layout walk). Docs: `e2e/README.md`.
- Re-baseline with `npm run test:visual:update` after the RU/ES native review (I-01.15/16) changes strings. Unblocks I-09.23 (theme screenshots can reuse this config).

## Value

A layout regression in any language is caught by a local test run before it reaches users.

## Acceptance criteria

- [x] Visual test suite runs locally against the docker-compose stack
- [x] Intentional changes are updated with one command

