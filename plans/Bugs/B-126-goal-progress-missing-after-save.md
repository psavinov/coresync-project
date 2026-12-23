# B-126 · Goal in numbers: no progress line after saving the numbers until a reload

| Field | Value |
|-------|-------|
| **ID** | B-126 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`canvas/GoalDetail.js`) |
| **Found in** | Specs run (GOAL-034) |
| **Related tasks** | I-04.33 |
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

The goal page shows an edit at once and asked for the progress at that moment, before the server had saved the numbers. The answer was empty and nothing asked again, so "0 of 1 runs" appeared only after a reload.

## Fix

The progress is asked for again when the goal's version changes (it was saved), and an older answer can't overwrite a newer one. Test in `goalDetail.test.js`; spec GOAL-034.
