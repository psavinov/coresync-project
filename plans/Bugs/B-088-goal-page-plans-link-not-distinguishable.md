# B-088 · Goal page: "See what each plan includes" link not distinguishable from its text (axe)

| Field | Value |
|-------|-------|
| **ID** | B-088 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · accessibility / UpgradePrompt |
| **Found in** | testplans 20 A11Y-008 (axe, light + dark), `/app/goals/<id>` on Free, run |
| **Related tasks** | DS-24, A11Y-008 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed in the same pass as the test-plan update (before the "file, don't fix" rule was applied; the owner
  was told). Regression: A11Y-008 passes again.

## Description

axe `link-in-text-block` (serious) on the goal page in both themes: the upgrade prompt's link to `/help/plans` is
only told apart from the sentence by colour, at less than 3:1 against the text.

## Steps to reproduce

1. As Free, open a goal page; run axe (A11Y-008).

## Expected

No serious issues.

## Actual

`serious · link-in-text-block · a[href$="plans"]` in light and dark.

## Analysis

`styles/base.css` sets `a { text-decoration: none }` globally; links inside running text had no other cue.
Fix: `p a:not([class])` is underlined (base.css), documented in `docs/design-system.md` › Colour.

## Acceptance criteria

- [x] A11Y-008 passes on the goal page in both themes.
