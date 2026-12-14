# 13 · Settings › Account

Password, two-step verification, passkeys, sessions, calendar link, import, export and account deletion. Use **a new
account** for anything that changes the password or deletes the account.

### ACC-001 · Change password
- User: a new account
- Steps: 1. Account › "Change password". 2. Current password, New password twice. 3. Save.
- Expected: Saved. Log out and in: only the new password works. Inbox and Mailpit: "Your password was changed".

### ACC-002 · Wrong current password
- User: a new account
- Steps: 1. Change password with a wrong current password.
- Expected: Refused; nothing changes.

### ACC-003 · New passwords don't match
- User: a new account
- Steps: 1. Type different new passwords.
- Expected: "The passwords don't match."

### ACC-004 · Weak new password
- User: a new account
- Steps: 1. New password `password123`.
- Expected: The strength meter shows weak; saving is refused.

### ACC-010 · Turn on two-step verification
- User: a new account
- Steps: 1. "Two-step verification" › "Turn on". 2. Scan the QR code with an authenticator app (or use "Can't scan?
  Enter this key in the app"). 3. Enter the 6-digit code › "Verify and turn on".
- Expected: "Set up two-step verification" dialog; the code field has focus. After verifying: "Save your recovery
  codes" with Copy and Download. After "I've saved them": the section shows "10 recovery codes left" with "New
  recovery codes" and "Turn off" (right-aligned like the other buttons). Inbox: "Two-step verification was turned on".

### ACC-011 · Wrong setup code
- User: a new account
- Steps: 1. In setup enter `123456`.
- Expected: The code is refused; two-step stays off.

### ACC-012 · Copy and download recovery codes
- User: a new account (in the recovery codes step)
- Steps: 1. "Copy". 2. "Download".
- Expected: "Copied"; a text file with the 10 codes downloads.

### ACC-013 · New recovery codes
- User: an account with two-step on
- Steps: 1. "New recovery codes". 2. Confirm it's you.
- Expected: A fresh set; old codes stop working. Inbox: "New recovery codes were created".

### ACC-014 · Turn off two-step
- User: an account with two-step on
- Steps: 1. "Turn off". 2. Confirm with password/code.
- Expected: Off; the next login doesn't ask for a code. Inbox: "Two-step verification was turned off".

### ACC-020 · Add a passkey
- User: a new account, in Chrome (DevTools › More tools › WebAuthn › add a virtual authenticator if you have no
  fingerprint reader)
- Steps: 1. Passkeys › "Add a passkey". 2. Confirm on the device.
- Expected: "Passkey added. You can now log in with it." Listed with "Added <date>", "not used yet". Inbox: "A passkey
  was added to your account".

### ACC-021 · Rename a passkey
- User: the account from ACC-020
- Steps: 1. "Rename" › "Work laptop" › save.
- Expected: The new name is shown.

### ACC-022 · Remove a passkey
- User: the account from ACC-020
- Steps: 1. "Remove" › confirm.
- Expected: Removed; it can no longer be used to log in. Inbox: "A passkey was removed from your account".

### ACC-023 · Browser without passkeys
- User: any, in a browser without WebAuthn
- Steps: 1. Open Passkeys.
- Expected: "This browser doesn't support passkeys."

### ACC-030 · Where you're logged in
- User: Free logged in on two browsers
- Steps: 1. Look at "Where you're logged in".
- Expected: Both sessions as "<browser> on <OS>" with "Last active <date>"; the current one is marked "This device".

### ACC-031 · Log out another session
- User: Free (two sessions)
- Steps: 1. "Log out" on the other session.
- Expected: It disappears from the list; that browser is logged out at its next action.

### ACC-040 · Calendar subscription link
- User: Free (has actions)
- Steps: 1. "Calendar subscription" › "Get calendar link".
- Expected: "Your private calendar link" with Copy and "Open in calendar app", the warning "Anyone with this link can
  see your actions. Don't share it." and "No calendar has read it yet".

### ACC-041 · Calendar app reads the link
- User: Free
- Steps: 1. Add the link to Google Calendar / Apple Calendar as a subscription (or open it in a browser).
- Expected: Your actions appear as events. The settings line changes to "Last read by a calendar: <date>".

### ACC-042 · New calendar link
- User: Free (has a link)
- Steps: 1. "New link" › confirm.
- Expected: "New calendar link created." The old link stops working.

### ACC-043 · Turn off the calendar link
- User: Free (has a link)
- Steps: 1. "Turn off" › confirm.
- Expected: "Calendars subscribed to it stop showing your actions." The link stops working.

### ACC-050 · Import: templates
- User: Free
- Steps: 1. "Import values, goals and actions" › download a template.
- Expected: A CSV/spreadsheet template with columns value, value weight, goal, goal weight, minimum, target, stretch,
  deadline, action, repeat, level.

### ACC-051 · Import: preview
- User: Free
- Steps: 1. Fill the template with 3 rows (one with an existing value). 2. "Choose a file".
- Expected: "Reading the file…", then a table "What each row of the file would do" with Row, "Value › goal › action",
  Result ("Will be added" / "Already there").

### ACC-052 · Import: bad rows are skipped
- User: Free
- Steps: 1. Import a file with a weight of 7, a date "30/06/2027" and an action without a goal.
- Expected: "3 rows have problems and will be skipped." with reasons: "The value weight must be a whole number from 1
  to 5.", "The deadline must be a date like 2027-06-30.", "An action needs a goal on the same row."

### ACC-053 · Import: confirm
- User: Free
- Steps: 1. After a preview click "Import <n> items".
- Expected: The values, goals and actions are created; re-importing the same file shows them as "Already there".

### ACC-054 · Import: file too large
- User: Free
- Steps: 1. Choose a 2 MB file.
- Expected: "This file is larger than 1 MB."

### ACC-055 · Import: plan limit
- User: Free with 9 values
- Steps: 1. Import a file with 3 new values.
- Expected: Rows over the limit are skipped with "Your plan's limit on values is reached."

### ACC-060 · Download my data
- User: Free
- Steps: 1. "Download my data".
- Expected: "Preparing…", then "Your download has started." The file contains your profile, values, goals, actions,
  check-ins and consents, and no other user's data and no password hash.

### ACC-070 · Delete account: confirmation
- User: a new account
- Steps: 1. "Delete account".
- Expected: "Delete your account?" asking you to type your email. "Delete forever" stays disabled until the email is
  typed exactly.

### ACC-071 · Delete account
- User: a new account
- Steps: 1. Type the email › "Delete forever".
- Expected: "Deleting…", then you are logged out on the home page. Logging in fails. The address can be used for a new
  sign-up.

### ACC-072 · Deleted account disappears from community
- User: a new account that was in the community and a contact of Advanced
- Steps: 1. Delete the account. 2. Log in as Advanced › Contacts.
- Expected: The contact and chat are gone or shown as no longer available.
