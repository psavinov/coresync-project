# I-14.14 · Help center pages (en/ru/es)

| Field | Value |
|-------|-------|
| **ID** | I-14.14 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.03 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.4 Help center |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Markdown in repo rendered at build time; routes `/help/*`
- [x] 2. FAQ for core concepts; link targets for help tooltips
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Pages are Markdown in `frontend/coresync/src/help/content/<en|ru|es>/<slug>.md` (index, values, goals, targets, actions, report-score, faq), rendered to HTML **at build time** by the `help-markdown` Vite plugin (`scripts/markdown.mjs`: small escaped subset — headings, paragraphs, lists, bold/italic/code, links; only relative or https links allowed). No new dependency. Each page is its own lazy chunk; initial JS unchanged (158.7 KB gzip).
- Routes `/help` and `/help/:slug` (`routes/Help.js`, public; in-page help links navigate in-app; unknown slug → Not found; language falls back to English). Footer link "Help"; route title `page_title.help`.
- "Learn more" link targets: `FieldHelp` takes `learnMore="<slug>"` (opens a new tab so an open editor isn't lost) — value catalogue + importance → values; goal title, deadline → goals; min/mid/max → targets; action summary → actions; report "How is this calculated?" → report-score. All links go through `helpPath()`, which throws on an unknown slug.
- Content written by Claude (EN/RU/ES), checked against the app's own labels (RU "Норма", ES "Esperado", etc.) and the report's calculation text; contact is info@coresync.me (no in-app feedback widget yet). Owner review of the wording is welcome.
- Tests: `frontend/coresync/src/__tests__/help/helpCenter.test.js` (every page in every language with a title, every in-page and "Learn more" link resolves, Markdown escaping and unsafe links rejected, route rendering and in-app navigation, language fallback).

## Value

Users understand values, goals, targets, actions and the report score from short, localized help pages linked from "?" tooltips.

## Acceptance criteria

- [x] Every "Learn more" link resolves

