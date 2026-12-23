# B-009 · Settings dialog jumps in size when switching to the Security tab

| Field | Value |
|-------|-------|
| **ID** | B-009 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · settings dialog |
| **Found in** | Settings → Security (`components/AccountSecurity.js`, `components/Settings.js`) |
| **Related tasks** | I-05.07, I-05.08, I-05.09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (fd3685e). `AccountSecurity`: `PasswordSection` (title, one-line note, Change password button) opens `ChangePasswordDialog` (current / new + strength meter / confirm, Cancel + Change password; success message then Close). Password and Delete account are compact rows (`.cs-setting-row`). `vendor.css`: `.settings-modal .modal-content` has a fixed `height: min(45rem, 100vh - 3.5rem)` (100% when fullscreen below 576 px), the body is a flex column and `.tab-content` scrolls; sessions list capped at 10rem (`.cs-sessions-list`). Found while verifying: nested dialogs (incl. the existing Delete account confirm) rendered with `display: none` (Bootstrap `.modal`), so they were invisible and Escape closed Settings; both are now portalled to `<body>` with `.cs-dialog` (visible, dimmed backdrop). "This device" badge uses `text-bg-success` (was green on green). Measured in Chrome: modal 720 px on all four tabs at 1280×900 with nothing scrolling, fullscreen at 390 px; focus lands on Current password, Escape closes only the password dialog and returns focus to the button. Tests: `AccountSecurity.test.js` (5 password tests).

## Description

The Settings dialog has four tabs: General, Social, Privacy, Security. General, Social and Privacy keep the dialog the same height; switching to Security makes it taller, so the dialog visibly jumps. It looks broken.

## Steps to reproduce

1. Open Settings from the profile menu.
2. Switch between General → Social → Privacy → Security.

## Expected

The dialog keeps the same size on every tab.

## Actual

On Security the dialog grows (the inline change-password form, the sessions list and Delete account are taller than the 45rem minimum the other tabs fit in).

## Analysis

`AccountSecurity` renders the whole change-password form (three fields, strength meter, button) inline, above the sessions list (one row per device, unbounded) and Delete account. The dialog only has `min-height: 45rem`, so taller content grows it.

Proposed (from the report): make **Change password** an action button that opens its own dialog with current / new / confirm fields and its own Save, like Delete account already does. Also bound the sessions list so many devices can't grow the tab, and give the tab area a fixed height so no tab can resize the dialog.

## Acceptance criteria

- [x] Security shows a "Password" section with a Change password button; the form (current, new + strength meter, confirm, Cancel / Change password) opens in a separate dialog, with its errors and success message there
- [x] The Settings dialog has the same height on all four tabs (desktop); long content scrolls inside the tab area
- [x] Many sessions scroll inside the list instead of growing the tab
- [x] Keyboard: focus moves into the password dialog and returns to the button on close; Escape closes only the password dialog
