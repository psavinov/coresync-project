# 02 · Sign-up and email verification

Use **a new account** for every case (a fresh email address each time). All emails arrive in Mailpit.

### SIGN-001 · Sign up with email and password
- User: a new account
- Steps: 1. Home › "Sign up". 2. Fill Name, Email, Password, Confirm password, Date of birth (an adult). 3. Tick the
  terms box. 4. Wait until the bot check finishes. 5. Click "Sign up".
- Expected: You are logged in and taken to the setup wizard ("Welcome to CoreSync", see 04-onboarding). A banner
  asks you to confirm your email address.

### SIGN-002 · Verification email arrives
- User: the account from SIGN-001
- Steps: 1. Open Mailpit.
- Expected: One email to the new address with a confirmation link, in the language you used in the app.

### SIGN-003 · Confirming the email address
- User: the account from SIGN-001
- Steps: 1. Click the link in the email.
- Expected: The app says "Thanks! Your email address is confirmed." The confirm-email banner is gone.

### SIGN-004 · Used or broken verification link
- User: the account from SIGN-001
- Steps: 1. Click the same link again (or change one character of it).
- Expected: "This link is invalid or has expired." with a "Resend link" button.

### SIGN-005 · Resend verification link
- User: a new, unconfirmed account
- Steps: 1. In the confirm-email banner (or SIGN-004 screen) click "Resend link".
- Expected: "Sent! Check your inbox." A new email is in Mailpit; its link works.

### SIGN-006 · Name is required
- User: a new account
- Steps: 1. Leave Name empty, fill the rest. 2. Click "Sign up".
- Expected: "Enter your name." next to the field and in the error summary at the top. No account is created.

### SIGN-007 · Invalid email address
- User: a new account
- Steps: 1. Enter `not-an-email` as Email. 2. Click "Sign up".
- Expected: "Enter a valid email address."

### SIGN-008 · Passwords must match
- User: a new account
- Steps: 1. Type different passwords in Password and Confirm password. 2. Click "Sign up".
- Expected: "The passwords don't match."

### SIGN-009 · Weak password is refused
- User: a new account
- Steps: 1. Use the password `password123`. 2. Click "Sign up".
- Expected: The strength meter shows "Very weak" or "Weak" while typing. Sign-up is refused with "Try a longer phrase
  or mix in more words." (or a "known breached password" message).

### SIGN-010 · Strength meter reacts while typing
- User: a new account
- Steps: 1. Type a short password, then keep adding words until it is a long phrase.
- Expected: "Password strength" moves from Very weak up to Strong / Very strong as you type.

### SIGN-011 · Terms must be accepted
- User: a new account
- Steps: 1. Don't tick the terms box. 2. Click "Sign up".
- Expected: "Please agree to the Terms and Conditions."

### SIGN-012 · Date of birth is required
- User: a new account
- Steps: 1. Leave Date of birth empty. 2. Click "Sign up".
- Expected: "Please enter your date of birth."

### SIGN-013 · Under 16 can't sign up
- User: a new account
- Steps: 1. Enter a date of birth 15 years ago. 2. Click "Sign up".
- Expected: Sign-up is refused with a message that CoreSync is for people aged 16 and over.

### SIGN-014 · Email already in use
- User: a new account form
- Steps: 1. Sign up with `free@coresync.me`.
- Expected: Sign-up is refused with a message that the email is taken. No second account exists.

### SIGN-015 · Disposable email addresses are refused
- User: a new account
- Steps: 1. Sign up with an address at a throw-away domain, e.g. `test@mailinator.com`.
- Expected: Sign-up is refused with a message asking for a permanent address.

### SIGN-016 · Bot check runs before sending
- User: a new account
- Steps: 1. Fill the form very quickly and click "Sign up" at once.
- Expected: If the check isn't done yet you see "One moment, we're checking you're not a bot." and the form is sent
  once it finishes. No error.

### SIGN-017 · "Send me CoreSync news" is off by default
- User: a new account
- Steps: 1. Open the sign-up dialog.
- Expected: The news checkbox is unticked. After signing up without ticking it, Settings › Profile shows "Send me
  CoreSync news" off.

### SIGN-018 · Switch between sign-up and log-in
- User: nobody
- Steps: 1. In the sign-up dialog click "Log in" ("Already have an account?"). 2. In the login dialog click "Sign up".
- Expected: Each link swaps to the other dialog; only one dialog is open at a time.

### SIGN-019 · Sign up with Google
- User: a Google account that has never used CoreSync
- Steps: 1. Sign-up dialog › "Sign up with Google". 2. Pick the Google account. 3. Enter date of birth, tick the terms
  box. 4. "Sign up".
- Expected: The form says "Signing up with Google as <your name>. No password needed." and has no password fields.
  You are logged in; no confirm-email banner (Google already confirmed the address).

### SIGN-020 · Undo Google sign-up choice
- User: nobody
- Steps: 1. Start SIGN-019 up to step 2. 2. Click "Use email and password instead".
- Expected: The normal form with password fields returns.

### SIGN-021 · Welcome screen in the chosen language
- User: a new account
- Steps: 1. Switch the app to Español before signing up. 2. Sign up.
- Expected: The setup wizard and the verification email are in Spanish.

## Private beta: invite codes (BR-19)

The E2E stack runs with open sign-up (`SIGNUP_INVITE_CODES` unset); the spec mocks the API for SIGN-022.

### SIGN-022 · Invite-only sign-up
- User: nobody; API with `SIGNUP_INVITE_CODES="FAMILY:20"`
- Steps: 1. Open `/?invite=FAMILY`. 2. Clear "Invite code" and try to sign up. 3. Type a wrong code and sign up.
  4. Use `FAMILY` and sign up.
- Expected: 1. The sign-up dialog opens by itself, with "Invite code" filled in ("FAMILY") and the help "CoreSync is
  in a private beta. Enter the code from your invitation." 2. "Enter your invite code." next to the field. 3. "This
  invite code isn't valid or has been used up." 4. The account is created. Once a code's limit is reached, the next
  sign-up with it gets the message from step 3. Signing up with Google asks for the code the same way. In Spanish and
  Russian every text is translated.

### SIGN-023 · Open sign-up has no invite field
- User: nobody; API without `SIGNUP_INVITE_CODES`
- Steps: 1. Open the sign-up dialog.
- Expected: No "Invite code" field; signing up works as in SIGN-001.
