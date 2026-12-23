# I-01.19 · Layout safeguards for longer RU/ES strings

| Field | Value |
|-------|-------|
| **ID** | I-01.19 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-01.18 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `overflow-wrap:anywhere` + `hyphens:auto` on cards and titles (relies on correct `lang`)
- [x] 2. Buttons `white-space:nowrap` with flexible padding; toolbar items collapse into a menu
- [x] 3. Value card title clamps to 2 lines with full text in `title`
- [x] 4. Walk all screens in `en-XA` at 375 px and fix overflow
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Steps 1–3 done; **open: step 4 (walk every screen in en-XA, RU, ES at 375 px in a real browser and fix overflow) — needs a by-eye pass** (`npm start`, pick "Pseudo (en-XA, dev)").
- CSS: `.canvas-node-title` `overflow-wrap:anywhere` + `hyphens:auto`; value titles (`.canvas-node-select`) clamp to 2 lines with the full title in `title`; `.modal-title`, `.breadcrumb-item`, `.card-title`, `.alert` wrap (utilities.css); editor footer buttons `nowrap` with `padding-inline: clamp(…)`; header buttons were already `nowrap`. The toolbar already collapses into "Add ▾" (I-01.08). CSS 34.5 KB.
- Tests: `src/__tests__/i18n/longStrings.test.js`.
- Step 4 automated: `npm run test:layout` (stack up via `npm run e2e:up`) walks landing, accessibility, forgot-password, Today, values, value, goal, goal editor, report, review and settings in en-XA, ru and es at 375 px and fails on any element or text run past the right edge or sideways page scroll; screenshots land in `e2e/.results-visual/<test>/<screen>.png`. New `playwright.visual.config.js` (shared with I-01.20) builds the SPA with `VITE_PSEUDO=1` so en-XA works in a production build; `LanguageSync` no longer lets the account language override en-XA and never PATCHes it. Only finding: the pseudo-locale's +40 % padding was one unbreakable `~` run (120+ chars on long paragraphs) → now word-sized chunks (`i18n-dev/pseudo.js`). Real RU/ES text: no overflow. Screens checked by eye from the screenshots (ru Today/report, es settings, en-XA goal editor).

## Value

Longer Russian and Spanish words never break cards, buttons or the toolbar.

## Acceptance criteria

- [x] No overflow at 375 px in `en-XA`, `ru`, `es`

