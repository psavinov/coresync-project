# B-107 · Mobile menu: the user menu opens below the fold and makes the menu sheet scroll

| Field | Value |
|-------|-------|
| **ID** | B-107 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / mobile menu (`components/ProfileBar.js`, `ProfileBar.module.css`, `Header.js`) |
| **Found in** | any page, viewport ≤ 991 px, logged in, main menu open → tap the user's name |
| **Related tasks** | B-007, B-053, B-106 |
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

In the mobile main menu, tapping the user's name opens the user menu, but it isn't visible: the menu sheet just becomes scrollable, and the user menu sits below the bottom of the screen.

## Steps to reproduce

1. Log in; viewport ≤ 991 px (checked at 390 × 700).
2. Open the main menu (hamburger), tap the name.

## Expected

The user menu appears on top, without making the main menu scroll.

## Actual

The sheet (`ul.top-nav`, `overflow-y: auto`) gets a scrollbar; the user menu spans 375–788 px on a 700 px screen.

## Analysis

The profile dropdown is placed by Popper (absolute, under the name) inside the sheet's scroll container, so it extends the sheet's scroll area instead of overlaying it; flip is off on purpose (B-007) so it never opens upwards.

Fix: `Header` passes `inSheet={mobileNavBar}` to `ProfileBar`. In the sheet the menu gets an align breakpoint (`{ lg: 'end' }`), which turns Popper off (`data-bs-popper="static"`), and `.sheet-menu` makes it `position: fixed` with the sheet's insets (top 55 px, 15 px sides), `max-height: calc(100dvh - 70px)` and its own scroll. The desktop menu is unchanged (Popper, B-007).

Verified in Chromium at 390 × 700, light theme: the sheet no longer scrolls, the menu spans 55–468 px and is the top element.

## Acceptance criteria

- [x] In the mobile sheet the user menu opens on top of the sheet, fully visible; the sheet doesn't become scrollable.
- [x] Desktop menu unchanged.
- [x] `profileMenu.test.js` "[B-107] …" and `cssArchitecture.test.js` "[B-107] …".
