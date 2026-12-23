# B-084 · Mobile menu stays open over the app after logging in from it

| Field | Value |
|-------|-------|
| **ID** | B-084 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · header (mobile menu) |
| **Found in** | DS-19 UX walk, 375 px |
| **Related tasks** | DI-006, B-047 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed, commit 38dd6fa. Regression: layout.test (2 cases), e2e/tests/mobile-overlays.spec.js; both fail on the old Header.

## Description

Below 992 px, Log in and Sign up sit in the header menu. Choosing one opened the dialog behind the still-open menu; after a successful login the app opened with the menu sheet covering it.

## Steps to reproduce

1. Open the landing page at 375 px, logged out.
2. Open the menu, choose Log in, log in.

## Expected

The app opens with the menu closed.

## Actual

The menu sheet stays open over the app until closed by hand.

## Analysis

`Header.js` only closed the menu for nav links (`handleMenuClick(…, true)`); the auth items didn't pass `closeNavBar`, and nothing reset `mobileNavBar` on login. Fix: close on the auth items, and reset on a change of the signed-in user id or of `openCanvas`.

## Acceptance criteria

- [x] After logging in from the mobile menu the menu is closed and the page is usable
