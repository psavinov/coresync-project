# B-033 · Dialogs don't reliably focus their main input (MFA code, editor title, later steps)

| Field | Value |
|-------|-------|
| **ID** | B-033 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · dialogs (`components/common/DialogShell.js` `useDialogFocus`, `EditorSurface.js`) / a11y |
| **Found in** | login → MFA code step; value / goal / action editors; other multi-step or input dialogs |
| **Related tasks** | FE-16, I-04.11, I-04.21, I-13.04 |
| **Owner** | — |
| **Last updated** | (fixed: all dialogs in the inventory; commit `f83053b`) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Checked in Chromium (`vite preview`):
  - Login dialog opens → `#login-email` focused ✅. Sign-up opens → `#name` focused ✅.
  - Login with MFA (login answer mocked as `{mfa_required, mfa_token}`) → the code step renders `#login-mfa-code` (has `data-autofocus`), but focus is on `<body>` ❌. The user has to click into the field before typing the code.
- Mechanism + login done: `useDialogFocus(onClose, focusKey)` / `<DialogShell focusKey>`: when the key changes, focus the step's `[data-autofocus]` field; without one, keep focus a step placed inside itself, else focus the dialog (never `<body>`). Login passes its step (`login` / `loading` / `forgot` / `mfa` / `mfa-recovery`): the code field is focused when the step appears, again after a failed code (the form unmounts during the request), and after switching to a recovery code. Verified in Chromium; tests: `mfa.test.js` (focus asserts, async failure), `fe-fixes.test.js` (focusKey cases).
- Rest of the inventory done (`f83053b`):
  - `DialogShell.js`: the marked field must be able to take focus (skips inactive tab panes / `[hidden]`, falls through to the next marked one); `focusKey === null` = busy, focus left alone. New `useStepFocus(key)` for a form nested in a dialog that owns its steps (forgot password inside Login).
  - Editors: Value: catalogue search (new) / dialog (edit: title read-only); Goal: title, or the first target when opened on Targets; Action: summary.
  - Two-step setup and Account security (change password, delete account): `focusKey` = request state → the field after an error, the dialog once done.
  - Password reset: one mechanism (`data-autofocus` + `useStepFocus`), the competing `emailRef` effect removed; Back / OK focused on the done step.
  - Reauth / Feedback / Invite / ContactActions already marked; reauth test now asserts focus.
  - Settings tabs: no autofocus by design: focus stays on the tab (ARIA tabs pattern); the sub-dialogs focus their fields.
  - Side effect fixed: an auto-focused field left untouched no longer shows its "required" error on blur (`FormErrors.js`: it counts as left only once typed in); found by `planning.spec.js`.
  - Tests: focus asserts in mfa, AccountSecurity, PasswordReset, reauth, goals, values, actions; E2E `e2e/tests/mfa-focus.spec.js` (real MFA account, TOTP computed in the test). 6 `goal-editor` baselines at 375 px re-recorded (focus ring on Minimum). `make verify-no-change` with VISUAL/E2E green.

## Description

When a dialog (or a new step inside one) opens and has a principal input, that input should have focus so the user can type immediately: MFA / recovery code, password re-entry, editor title, etc. Today it works only for an input that exists when the dialog first mounts and is marked `data-autofocus`.

## Steps to reproduce

1. Account with two-step verification on. Open Log in, enter email + password, submit.
2. The "Enter the code" step appears. Start typing.
3. Also: open Values → Add a value (or add a goal / action) and start typing.

## Expected

Focus lands on the step's / dialog's main input (code field, title field…), so typing goes straight in. On a dialog without a text input, focus goes to the dialog (current behaviour).

## Actual

MFA step: focus is on `<body>` (the submit button that had focus unmounted), and keystrokes go nowhere. Editors: no field marked as primary, so focus goes to the dialog container (to be confirmed per editor).

## Analysis

`useDialogFocus` (`components/common/DialogShell.js`) focuses `[data-autofocus]` **once, on mount** (`useEffect(…, [])`). It never runs again, so:

1. **Steps rendered later in the same dialog** don't get focus: Login's MFA step (`#login-mfa-code`), Login's "Forgot password" form, two-step setup's confirm code after the QR loads (`TwoStepVerification.js`), Account security's sub-forms, sign-up steps, if any.
2. **Fields with no `data-autofocus`**: `ValueEditor`, `GoalEditor`, `ActionEditor` (EditorSurface: title field), `Settings` inputs where a tab opens a form.
3. Focus left on a removed element falls back to `<body>`, so it also escapes the focus trap.

Fix idea: make focus follow the content. `useDialogFocus` takes a `focusKey` (the current step) and re-focuses `[data-autofocus]` (else the dialog) whenever it changes; steps that render later (MFA, forgot password, 2FA confirm) pass their step as the key. Mark the principal input of every dialog and step with `data-autofocus` (editors: the title). Open question for design: on phones, focusing a field opens the keyboard at once. Default: focus everywhere, as the first step already does.

Inventory (dialogs with inputs; `data-autofocus` today):

| Dialog / step | File | Principal input | Marked |
|---|---|---|---|
| Log in | `components/Login.js` | `#login-email` | ✅ works |
| Log in → MFA / recovery code | `components/Login.js` | `#login-mfa-code` | ✅ marked, ❌ not focused (later step) |
| Log in → Forgot password | `components/Login.js` (`ForgotPasswordForm`) | email | check |
| Sign up | `components/Signup.js` | `#name` | ✅ works |
| Password reset | `components/PasswordReset.js` | new password (has both a `useEffect` focus on email and `data-autofocus` on password: pick one) | check |
| Re-auth | `components/reauth/ReauthDialog.js` | `#reauth-password` | ✅ check |
| Two-step setup → confirm code | `components/TwoStepVerification.js` | `#mfa-setup-code` | marked, check (rendered after QR) |
| Account security: change password / delete account | `components/AccountSecurity.js` | `#current-password`, `#delete-account-secret` | marked, check (sub-forms opened later) |
| Value / goal / action editors | `canvas/ValueEditor.js`, `GoalEditor.js`, `ActionEditor.js` (`EditorSurface`) | title | ❌ none |
| Settings | `components/Settings.js` | per tab | ❌ none (decide per tab) |
| Feedback | `components/support/FeedbackDialog.js` | message textarea | ✅ check |
| Invite / contact actions | `components/community/InviteDialog.js`, `ContactActions.js` | first option / field | ✅ check |

## Acceptance criteria

- [x] Opening any dialog in the inventory focuses its principal input (or the dialog when it has none).
- [x] Moving to a new step inside a dialog (MFA code, forgot password, 2FA confirm, account-security sub-forms) focuses that step's principal input; focus never ends on `<body>` while a dialog is open.
- [x] Editors focus the title field (new and edit).
- [x] Focus still returns to the opener on close; Tab trap unchanged.
- [x] Unit tests per dialog/step (`document.activeElement`), plus an E2E check for login → MFA code.
