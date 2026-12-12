# 03 · Log in, log out, passwords and sessions

### AUTH-001 · Log in with email and password
- User: Free
- Steps: 1. Home › "Log in". 2. Enter the email and password. 3. "Log in".
- Expected: You land on the Today page (`/app`). Your initial or picture is shown in the header.

### AUTH-002 · Wrong password
- User: Free
- Steps: 1. Log in with a wrong password.
- Expected: A general message that the email or password is wrong. It doesn't say which one was wrong.

### AUTH-003 · Unknown email
- User: nobody
- Steps: 1. Log in with `nobody-here@example.com` and any password.
- Expected: The same message as AUTH-002 (no hint that the account doesn't exist).

### AUTH-004 · Empty fields
- User: nobody
- Steps: 1. Click "Log in" in the dialog without typing anything.
- Expected: "Enter your email and password."

### AUTH-005 · Too many wrong attempts are slowed down
- User: Free
- Steps: 1. Enter a wrong password 10+ times in a row.
- Expected: After several attempts you get "Too many requests, please try again later." Wait the time shown, then
  the right password works again.

### AUTH-006 · Session survives a page reload
- User: Free
- Steps: 1. Log in. 2. Reload the page.
- Expected: You stay logged in on the same page (a short loading spinner is fine).

### AUTH-007 · Log out
- User: Free
- Steps: 1. Profile menu (top right) › "Log out".
- Expected: You are back on the home page, logged out. Opening `/app` asks you to log in.

### AUTH-008 · Log out on all devices
- User: Free
- Before you start: Log in as Free in two different browsers (A and B).
- Steps: 1. In browser A: profile menu › "Log out on all devices". 2. In browser B, click anything in the app.
- Expected: Both browsers are logged out (B within a minute, at its next request).

### AUTH-009 · Forgot password: request a link
- User: Free
- Steps: 1. Login dialog › "Forgot your password?". 2. Enter `free@coresync.me`. 3. "Send link".
- Expected: A neutral confirmation (it says the same for unknown emails). Mailpit has a reset email.

### AUTH-010 · Forgot password for an unknown email
- User: nobody
- Steps: 1. Request a reset link for `nobody-here@example.com`.
- Expected: The same confirmation as AUTH-009. No email in Mailpit.

### AUTH-011 · Reset the password
- User: a new account (don't change the fixed accounts' passwords)
- Steps: 1. Request a reset link. 2. Open it. 3. Enter a strong new password twice. 4. "Save new password".
- Expected: "Reset your password" page; after saving you can log in with the new password and not the old one. A
  "Your password was changed" notice appears in the inbox and in Mailpit.

### AUTH-012 · Reset link works only once
- User: the account from AUTH-011
- Steps: 1. Open the same reset link again.
- Expected: The link is reported as invalid or expired.

### AUTH-013 · Reset rejects a weak password
- User: a new account
- Steps: 1. Open a fresh reset link. 2. Enter `password123` twice.
- Expected: The password is refused with a "too easy to guess" message.

### AUTH-014 · Back to log in from "forgot"
- User: nobody
- Steps: 1. Login › "Forgot your password?" › "Back to log in".
- Expected: The login form returns with the email field focused.

### AUTH-015 · Log in with two-step verification
- User: a new account with two-step verification turned on (see ACC-010)
- Steps: 1. Log in with email and password. 2. Enter the 6-digit code from the authenticator app. 3. "Log in".
- Expected: After step 1 a "Two-step verification" screen asks for the code; the code field has focus. After step 3
  you are in the app.

### AUTH-016 · Wrong two-step code
- User: as AUTH-015
- Steps: 1. Enter `000000` as the code.
- Expected: The code is refused; you stay on the code screen and can try again.

### AUTH-017 · Log in with a recovery code
- User: as AUTH-015
- Steps: 1. On the code screen click "Use a recovery code instead". 2. Enter one saved recovery code.
- Expected: You are logged in. Settings › Account shows one recovery code fewer. The inbox shows "A recovery code was
  used to sign in".

### AUTH-018 · A recovery code can't be reused
- User: as AUTH-017
- Steps: 1. Log out and log in again with the same recovery code.
- Expected: The code is refused.

### AUTH-019 · Sign in with a passkey
- User: a new account with a passkey added (see ACC-020)
- Steps: 1. Login dialog › "Sign in with a passkey". 2. Confirm with the device (fingerprint, PIN or Chrome's
  virtual authenticator).
- Expected: You are logged in without typing a password.

### AUTH-020 · New login notice
- User: Free
- Steps: 1. Log in from a browser you haven't used before (or a private window).
- Expected: The inbox shows "New login from <browser on OS>" and Mailpit has a new-login email.

### AUTH-021 · Updated terms ask for consent again
- User: Free
- Before you start: Ask the developer to publish a new Terms version on the local stack.
- Steps: 1. Log in.
- Expected: A "We updated our Terms of service" dialog blocks the app until you click "Accept and continue" (or
  "Log out"). After accepting it doesn't appear again.

### AUTH-022 · Login dialog focus
- User: nobody
- Steps: 1. Open "Log in".
- Expected: The cursor is in the Email field; Tab moves through the fields and buttons and stays inside the dialog;
  Escape closes it.
