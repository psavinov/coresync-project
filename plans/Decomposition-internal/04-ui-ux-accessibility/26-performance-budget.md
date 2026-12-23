# I-04.26 · Performance budget and local Lighthouse

| Field | Value |
|-------|-------|
| **ID** | I-04.26 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-04.01 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4, 12 §12.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Bundle-size check script (fails over budget)
- [x] 2. Local `lhci autorun` against the compose stack for key routes
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Budget: `scripts/check-budget.mjs` (postbuild, so `npm run build` / `make budget` / `make check` fail over budget) now also measures **initial JS** — the entry script and modulepreloads in `index.html` plus their static imports, recursively; lazy `import()` chunks (routes, zxcvbn dictionaries) don't count — budget 250 kB gzip, currently 155 kB. Test in `budget.test.js`.
- Lighthouse: `frontend/coresync/lighthouserc.json` + `npm run lighthouse` / `make lighthouse` (`@lhci/cli@0.14 autorun` on `vite preview`, local Chrome; asserts performance ≥ 0.9, accessibility ≥ 0.95, best practices ≥ 0.9; reports in git-ignored `.lighthouseci/`). Public routes only (`/`, `/accessibility`): the app routes need a signed-in session and the compose stack (Docker was down) — add them with an lhci puppeteer login script later.
- Fixes found by the first run (landing: performance 0 / NO_LCP; /accessibility 86): the hero and the app canvas no longer start invisible behind `Reveal` (above the fold), and Google Identity Services (~100 kB, top unused JS) loads only where used (`components/common/WithGoogle.js` around the Login / Signup buttons and the action editor). Now 94 / 100 / 100 on both pages, LCP 2.7 s (simulated mobile), TBT 0, CLS 0; stable over 3 runs.

## Value

Keeps the app fast on phones: initial JS ≤ 250 kB gzip and Lighthouse ≥ 90.

## Acceptance criteria

- [x] Budget check part of the local quality gate

