# B-114 · Importance slider: the track blends into the background (dark), too faint (light)

| Field | Value |
|-------|-------|
| **ID** | B-114 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · design system (`styles/vendor.css`, `util/rangeFill.js`; value / goal editors, onboarding) |
| **Found in** | value and goal editors, onboarding importance step; both themes |
| **Related tasks** | DS-14, I-04.26 |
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

The importance slider's track looks almost like the background in the dark theme and is too faint in the light theme.

## Analysis

Bootstrap's `.form-range` track uses `--bs-secondary-bg`: `--cs-surface` in the dark theme (the dialog's own colour: invisible), `--cs-surface-2` (#EDF0F4) on white in the light one (1.1:1; WCAG 1.4.11 wants 3:1 for a control). The thumb was compiled to the light theme's primary (#1A5FD0) in both themes.

## Fix

- Track: `--cs-border-strong`, the boundary token (≥ 3:1 on surface and page in both themes).
- Filled part up to the thumb in `--cs-primary`: Firefox via `::-moz-range-progress`; WebKit/Blink via a gradient on the track driven by `--cs-range-fill` (0–1), set by `rangeFill(value)` on the three sliders.
- Thumb: `--cs-primary` of the current theme.

Checked rendered from the production CSS in Chromium, Firefox and WebKit, light and dark, at values 1, 3 and 5: same look in all three.

## Acceptance criteria

- [x] Track visible (≥ 3:1) in both themes, with the chosen part filled; thumb in the theme's primary.
- [x] `rangeFill.test.js` "[B-114] …".
