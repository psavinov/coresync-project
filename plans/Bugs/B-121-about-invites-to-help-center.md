# B-121 · About section doesn't point to the Help center for the details

| Field | Value |
|-------|-------|
| **ID** | B-121 |
| **Type** | Bug (UX) |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`components/About.js`, `landing/landing.module.css`, `locales/*/landing.json`) |
| **Found in** | landing page, About section, all languages |
| **Related tasks** | B-046, DS-17, I-14.14 |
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

The About section explains CoreSync in three short steps but doesn't invite visitors to the Help center, where values, targets, check-ins and the score are explained in detail. The only way there was the footer link.

## Fix

The section now ends with "Want the details? Our Help center explains values, targets, check-ins and how your score is calculated." and a link "Explore the Help center ›" to /help (en/es/ru), on its own line with a 44 px target. Uses a router `Link` in the app, a plain link when rendered standalone.

Checked in Chromium at 1280 px (light) and 390 px (dark): spacing and wrapping fine; the link opens the Help center.

## Acceptance criteria

- [x] About invites to the Help center with a visible link, in en/es/ru.
- [x] `layout.test.js` "[B-121] …"; `enCatalogue.test.js` row #33 updated (lengths kept short).
