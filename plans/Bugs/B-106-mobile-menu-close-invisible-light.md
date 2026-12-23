# B-106 · Mobile menu: the close cross is invisible in the light theme

| Field | Value |
|-------|-------|
| **ID** | B-106 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / mobile menu (`components/Header.module.css`) |
| **Found in** | any page, viewport ≤ 991 px, light theme, main menu open |
| **Related tasks** | DS-14, B-053 |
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

On mobile, in the light theme, the main (personal) menu opens but its close cross (top right) can't be seen.

## Steps to reproduce

1. Light theme, viewport ≤ 991 px.
2. Tap the menu (hamburger) icon in the header.

## Expected

A clearly visible close cross at the top right of the open menu.

## Actual

The cross is dark ink on the near-black overlay: practically invisible. It is still there and works when tapped.

## Analysis

`.menu-toggle` takes `color: var(--hdr-fg)`, which is `--cs-text` (dark in the light theme, since DS-14 made the header surface-coloured). When the menu is open, `.nav-open` paints the whole screen with `--cs-overlay-strong`, which is dark in both themes, and the toggle (now the close cross) sits on that scrim. Dark theme was fine only because `--cs-text` is light there.

Fix: `.nav-open .menu-toggle` sets `color: var(--cs-white)`; the overlay is dark in both themes, so white keeps its contrast.

## Acceptance criteria

- [x] The close cross is white on the open menu's overlay in the light and dark themes.
- [x] `cssArchitecture.test.js`: "[B-106] mobile menu: the close cross is white on the dark overlay in both themes".
