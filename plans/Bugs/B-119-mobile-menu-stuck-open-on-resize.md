# B-119 · Mobile menu stays open with no close button after widening the window to desktop

| Field | Value |
|-------|-------|
| **ID** | B-119 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`components/Header.js`) |
| **Found in** | any page with the main header; resizing (or rotating a tablet) across 992 px |
| **Related tasks** | B-106, DI-006 |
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

Open the main menu in mobile width (close cross shown), then widen the window to desktop width without closing it: the menu overlay stays, the cross disappears, and the menu can't be closed.

## Analysis

The open state (`mobileNavBar`) is React state; the toggle (cross) is only displayed below 992 px (`@media (max-width: 991px)`), while `.nav-open` (the full-screen overlay) has no media condition. Nothing reset the state when the viewport crossed the breakpoint.

## Fix

While the sheet is open, `Header` listens to `matchMedia('(min-width: 992px)')` and closes the sheet as soon as it matches (also on rotation); the listener is removed once closed.

Checked in Chromium: open at 390 px → widen to 1280 px: sheet closed, no overlay; back at 390 px it stays closed.

## Acceptance criteria

- [x] Widening past the desktop breakpoint closes the open menu.
- [x] `layout.test.js` "[B-119] …".
