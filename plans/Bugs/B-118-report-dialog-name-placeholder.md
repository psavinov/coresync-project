# B-118 · Report dialog shows a raw "{{name}}" placeholder

| Field | Value |
|-------|-------|
| **ID** | B-118 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`components/community/ContactActions.js`, i18n) |
| **Found in** | Community → Contacts → ⋯ → Report, all languages |
| **Related tasks** | I-06 (community reports), I-01.02 |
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

The contact report dialog reads "Reports go to our moderators. {{name}} won't be told who reported them.": the person's name isn't filled in.

## Analysis

`ContactActions.js` called `t('community.report.intro')` without `{ name }` (the title next to it passed it). A scan of every `t('key')` call without options against the English catalogue found no other case.

## Fix

- Pass `{ name }` to the intro.
- New `i18n/placeholderValues.test.js`: fails when any `t('literal.key')` call without options targets a string with `{{placeholders}}`, so this class of bug can't come back unnoticed.

## Acceptance criteria

- [x] The intro names the person in en/es/ru.
- [x] `communityContactsChat.test.js` (intro text), `placeholderValues.test.js` "[B-118]".
