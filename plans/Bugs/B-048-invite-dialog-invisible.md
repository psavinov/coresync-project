# B-048 · "Invite" on a Community card seems to do nothing: the invite dialog opens invisibly

| Field | Value |
|-------|-------|
| **ID** | B-048 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · dialogs (`components/common/DialogShell.js`, `community/InviteDialog.js`, `community/ContactActions.js`) |
| **Found in** | Community › Discover › Invite (also Contacts › Report, the password-reset dialog) |
| **Related tasks** | I-06.11, I-06.20, FE-16 |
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

Clicking "Invite" on a Discover card showed nothing and no invite was sent (no `POST /social/invites` in the API log).
The dialog was mounted, but `DialogShell` renders `<div class="modal show …">` and Bootstrap's `.modal` is
`display: none`; only dialogs passing `login-modal`, `settings-modal` or `cs-dialog` (vendor.css: `display: block`)
were visible. The invite dialog, the contact Report dialog and the password-reset dialog passed no class. Unit tests
run without Bootstrap's CSS, so they found the dialog and passed.

## Steps to reproduce

1. With `social` on, as Premium open Community › Discover and click "Invite" on a card: nothing appears.

## Expected

The invite dialog opens (preset message, optional note, "Send invite"), and sending shows "Invite sent to <alias>."

## Fix

- `DialogShell`: always `d-block`, so every dialog is displayed whatever class it passes.
- Invite and Report dialogs use `cs-dialog`, so the page behind is dimmed like the other app dialogs.

## Tests

- `communityDiscover.test.js`: the invite dialog carries `modal d-block`.
- `fe-fixes.test.js`: with Bootstrap's `.modal` / `.d-block` rules applied, a DialogShell without a class computes to
  `display: block`. Both fail without the fix.
- Full suites green: frontend 1307 tests, lint, typecheck; e2e 19/19; build within budgets.
  Checked on the local stack as Premium: the dialog shows, "Send invite" → 201 and the "Invite sent" toast.
