# B-046 · The landing "What it is all about" section doesn't explain what CoreSync is

| Field | Value |
|-------|-------|
| **ID** | B-046 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · landing page (`components/About.js`, `landing/landing.module.css`, `locales/*/landing.json`) |
| **Found in** | Landing page, About section |
| **Related tasks** | I-01.02, I-09.07, B-045 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The About section was a heading "What it is all about" and three generic, justified paragraphs ("Life is busy…").
A visitor couldn't tell what the product is or how it works: nothing named values → goals → actions → report,
the levels, check-ins or accountability partners.

## Steps to reproduce

1. Open `/` and scroll to About (or click About in the header).

## Expected

A short, attractive section that says what CoreSync is in one sentence and how it works in a few plain steps,
in EN, ES and RU.

## Fix

- New heading and pitch: EN "Live by what matters most" / ES "Vive según lo que más te importa" /
  RU "Живите тем, что для вас важно", then one sentence: a goal app that starts with your values and shows honestly
  where your effort goes.
- Four numbered steps (`<ol>`, `ABOUT_STEPS`), each with a Lucide icon in a tinted circle (`--cs-primary-subtle`):
  1 Name your values · 2 Set goals that serve them (minimum / target / stretch) · 3 Act a little every day
  (check-ins, reminders, accountability partners) · 4 See where your effort goes (the report).
- Left-aligned text (no more justify); the figure keeps its place (5 of 12 columns). Catalogue keys:
  `about.{title, lead, steps.{values,goals,actions,report}.{title,text}}`; old `p1–p3` removed.
- CSS is trimmed to stay within the 35 KB gzip CSS budget (`check-budget.mjs`; 4 bytes to spare now).

## Tests

- `frontend/coresync/src/__tests__/components/about.test.js`: heading, pitch, four ordered steps.
- `enCatalogue.test.js` row #33 updated to the new shape; `layout.test.js` and `canvas/integration.test.js` use the new heading.
- Full frontend suite green (1303 tests), lint, typecheck, i18n, contrast; production build passes its budgets.
  Checked on the local stack: screenshots in EN light, RU dark and ES at 390 px.
