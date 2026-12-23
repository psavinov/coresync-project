# B-083 · Header: Log in / Sign up buttons get the nav links' hover underline

| Field | Value |
|-------|-------|
| **ID** | B-083 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · header (public nav) |
| **Found in** | Landing header, desktop |
| **Related tasks** |  |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner.
- Fixed. Header.module.css: the underline pseudo-element is `.nav>ul>li>.lnk:not(.btn-top):before`, so the auth buttons (btn-top + lnk) have none; hover/active rules unchanged. CSS budget still OK (35.0 KB). Checked in Chromium on a preview build at 1280 px: hovering About shows the underline (::before content "", scaleX(1)); Log in / Sign up have ::before content none.


## Description

Hovering a header nav link (Home, About, Pricing, Contact) shows the animated underline, as intended. Hovering the outlined Log in / Sign up buttons shows the same underline under the button, which a button shouldn't have.

## Steps to reproduce

1. Open the landing page logged out, desktop width.
2. Hover "Log in" or "Sign up".

## Expected

The button fills with the primary colour; no underline.

## Actual

The button fills and the nav underline also appears under it.

## Analysis

`Header.module.css` draws the underline with `.nav>ul>li>.lnk:before`; the auth buttons carry `lnk` too (for the shared nav font/colour), so they get it. Scope the `:before` rule to `.lnk:not(.btn-top)`; the hover/active rules only toggle visibility, so with no pseudo-element the buttons show nothing. Mobile sheet is unaffected (no underline there already).

## Acceptance criteria

- [x] Hovering Log in / Sign up shows no underline
- [x] Nav links keep their hover and active underline
