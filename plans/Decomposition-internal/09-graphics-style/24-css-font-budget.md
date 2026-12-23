# I-09.24 · CSS and font size budget

| Field | Value |
|-------|-------|
| **ID** | I-09.24 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-09.07, I-09.09 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.6 Budget |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Script measuring gzip sizes of built CSS and fonts; part of the local quality gate
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `scripts/check-budget.mjs` measures `build/assets`: all CSS gzip (level 9) ≤ 35 KB; woff2 a page loads for en/es/ru (Inter latin + cyrillic + cyrillic-ext) ≤ 120 KB; any non-Inter or non-woff2 font file fails (catches icon fonts). Runs as `postbuild` (so `npm run build` and CI fail over budget) and as `npm run check:budget`.
- Current: CSS 33.6 KB gzip, fonts per page 90.8 KB (173.9 KB shipped; latin-ext 85 KB is only fetched for glyphs outside Latin-1, Spanish needs none).
- To get under budget, dropped unused Bootstrap partials `toasts`, `button-group`, `images` from `bootstrap.scss` (was 35.2 KB after I-09.22).
- Tests: `src/__tests__/util/budget.test.js` (pass case, CSS over budget, fonts over budget, icon font).

## Value

Keeps styling lightweight: app CSS ≤ 35 KB gzip, fonts ≤ 120 KB, no icon font.

## Acceptance criteria

- [x] Gate fails when over budget (postbuild exits 1; tested)

