# B-108 · Mobile menu: the language selector tops the menu instead of sitting next to the theme, as on desktop

| Field | Value |
|-------|-------|
| **ID** | B-108 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Frontend · header / mobile menu (`components/Header.js`, `Header.module.css`) |
| **Found in** | any page, viewport ≤ 991 px, main menu open |
| **Related tasks** | I-01.04, B-053, B-107 |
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

The mobile menu shows the language selector first, above the page links; on desktop it sits after the links, next to the theme selector. The two layouts should match.

## Steps to reproduce

1. Viewport ≤ 991 px; open the main menu.

## Expected

The desktop order: page links, language, theme, log in / profile.

## Actual

Language, page links, theme, log in / profile.

## Analysis

I-01.04 put the language `<li>` first in the DOM to top the mobile sheet, and CSS `order` (`lang-item`/`theme-item` 1, `auth-item` 2) moved it after the links in the desktop flex bar. The mobile sheet is `display: block`, so `order` doesn't apply there. Keyboard order also differed from the desktop visual order.

Fix: the language `<li>` moves in the DOM to just before the theme `<li>`; the `order` rules are gone. One order for desktop, mobile and keyboard.

Verified in Chromium at 1280 and 390 px, logged out and logged in: both read `Home > About > Pricing > Contact > language > theme > log in / profile`.

## Acceptance criteria

- [x] Mobile sheet order matches the desktop bar.
- [x] `layout.test.js` "[B-108] one item order for desktop and the mobile sheet…".
