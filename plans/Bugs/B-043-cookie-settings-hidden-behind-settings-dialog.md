# B-043 · Settings › Social & privacy › Cookie settings opens the cookie panel behind the Settings dialog: it can’t be used

| Field | Value |
|-------|-------|
| **ID** | B-043 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · cookie consent (`components/CookieConsent.js`, `CookieConsent.module.css`) / dialogs |
| **Found in** | Settings › Social & privacy › "Cookie settings" |
| **Related tasks** | SF-039, B-038, I-13.04 |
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

"Cookie settings" in Settings › Social & privacy opens the cookie choices at the bottom of the screen, under the Settings
dialog, which covers it completely: none of its switches or buttons can be reached.

## Steps to reproduce

1. Settings › Social & privacy › "Cookie settings".

## Expected

The cookie choices on top, usable; closing them returns to Settings.

## Actual

The cookie card appears behind the Settings dialog's full-screen layer (`.modal`, z-index 1055).

## Analysis

The cookie card is a non-modal banner at z-index 996, deliberately below dialogs (B-038, so a first-visit notice never
blocks Log in / Sign up). Reopening it on request uses the same banner, so from inside a dialog it lands underneath.
Raising the banner's z-index would bring B-038 back. Fix: keep the first-visit notice as the non-modal banner, but when
"Cookie settings" is asked for explicitly (footer or Settings), show the same choices as a **modal dialog** portalled to
`<body>` at z-index 1070 (above Settings 1055 and editor surfaces 1050) with a dimmed backdrop, focus moved in and
trapped, Escape / backdrop closing it unchanged, and focus returning to the "Cookie settings" link.

## Acceptance criteria

- [x] From inside Settings, Cookie settings is a modal dialog on top; choices save; Escape returns focus to the link.
- [x] The first-visit notice stays a non-modal region. Tests: `__tests__/legal/legal.test.js` (B-043).
