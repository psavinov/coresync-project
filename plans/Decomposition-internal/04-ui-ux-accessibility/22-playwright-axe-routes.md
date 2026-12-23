# I-04.22 · Playwright + axe on every route (local)

| Field | Value |
|-------|-------|
| **ID** | I-04.22 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.15, I-04.01 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 Tooling |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `@axe-core/playwright` scan per route (logged-in and anonymous)
- [x] 2. Fail on serious/critical; report as HTML
- [x] 3. Fix initial findings
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- ✅. `frontend/coresync/e2e/axe.js` (`expectNoA11yViolations`: `@axe-core/playwright` 4.14, tags wcag2a/aa, wcag21a/aa, wcag22aa, best-practice; serious/critical fail as soft asserts; every scan attached to the Playwright HTML report as an HTML table + JSON). `e2e/tests/a11y.spec.js`: anonymous `/`, `/accessibility`, 404, forgot/reset/verify links, log-in + sign-up dialogs; signed-in landing, Today, values, value detail, goal detail, report, history, weekly review, map, inbox popover and the four settings tabs, in light **and** dark (`reducedMotion: reduce`). Runs in `npm run e2e` (≈ 16 s; full suite 9 passed, 1.3 min).
- Initial findings fixed: language toggle name didn't contain its visible ISO code (now "Language: English, EN", code uppercase in the DOM — axe drops parentheticals and compares tokens); report "Hide for 30 days" names now start with the visible text (`report:page.hide_named` EN/RU/ES); `.btn-outline-secondary` (Bootstrap #6C757D, 3.1–4.5:1) and dark `.btn-outline-danger` mapped to tokens in `vendor.css`; link buttons inside alerts use the alert link colour; report in-sentence links underlined (link-in-text-block); settings General/Social tabs lost `text-black` (black labels in dark). CSS 34.2 / 35 KB.
- Moderate/minor findings are reported but not blocking. Mobile viewport and RU/ES scans are not in this run (I-01.20 screenshots per locale can reuse `axe.js`).

## Value

Every screen is automatically checked for serious accessibility violations on each local test run.

## Acceptance criteria

- [x] Zero serious/critical violations on all routes

