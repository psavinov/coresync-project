# B-120 · Help center: "Write to us at info@coresync.me" — the address isn't a link

| Field | Value |
|-------|-------|
| **ID** | B-120 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Cosmetic |
| **Area** | Frontend (`scripts/markdown.mjs`, `help/content/*`) |
| **Found in** | /help (index) and /help/plans, en/es/ru |
| **Related tasks** | I-14.14 |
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

"Can't find an answer? Write to us at info@coresync.me." on the help center: the address is plain text, not clickable.

## Analysis

The help pages are Markdown rendered at build time by a small renderer that allows only relative and https link targets, so the address was written as plain text (index and plans pages, all three languages).

## Fix

- The renderer also accepts `mailto:` with a plain address (no `?subject=`/`bcc` parameters; anything else still fails the build).
- The six mentions are `[info@coresync.me](mailto:info@coresync.me)`.
- Tests: mailto rendering and rejection; no help page may contain an address outside a link.

The Contact and Accessibility pages already linked their addresses.

## Acceptance criteria

- [x] The address opens the mail app, in en/es/ru, on both pages.
- [x] `helpCenter.test.js` "[B-120] …".
