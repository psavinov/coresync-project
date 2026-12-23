# B-007 · Profile menu opens near the top-left corner on the first click

| Field | Value |
|-------|-------|
| **ID** | B-007 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / profile menu |
| **Found in** | Header, signed in (`components/ProfileBar.js`), any page, first open after load |
| **Related tasks** | I-04.02, FE-14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (1873c21). Reproduced in Chrome (1280 px): first open menu at top 46 px, pinned to the window's right edge; second open correct. Cause confirmed: `popperConfig={{ strategy: 'fixed' }}`. Now default positioning with `flip` disabled (`POPPER_CONFIG` in `ProfileBar.js`) and `align="end"`. Removing only the strategy made the menu flip upwards over the nav links in the short mobile panel, hence no flip. Measured after the fix, first and later opens identical: desktop menu top 69 px under a toggle ending at 67 px, right edges aligned (also when the page is scrolled); 390 px menu directly below the name. Tests: `profileMenu.test.js`.

## Description

After the page loads, the first click on the user name in the header opens the profile menu (My CoreSync, Settings, Log out, …) in the wrong place, near the top-left corner of the window. Closing and opening it again shows it in the right place, under the user name.

## Steps to reproduce

1. Sign in and reload any page.
2. Click your name in the header.

## Expected

The menu opens right under the user name on the first click.

## Actual

First open: near the top-left corner. Second and later opens: under the name.

## Analysis

`ProfileBar` passes `popperConfig={{ strategy: 'fixed' }}` to react-bootstrap's `Dropdown.Menu` (added for FE-14 so the menu stays visible under the fixed header). On the first open Popper computes the position while the menu is still `display: none` (Bootstrap shows it only with `.show`), so the first frame uses `position: fixed` with a zero offset — top-left. Later opens reuse the measured size. The header itself is `position: fixed`, so the menu (a child of it) doesn't need a fixed strategy to stay under it.

## Acceptance criteria

- [x] First click: the menu's top edge is just below the toggle and its right/left edge lines up with it
- [x] Same on every later open, on desktop and mobile widths
- [x] Menu stays visible when the page is scrolled (header is fixed)
