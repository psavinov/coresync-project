# 11 · Settings › Profile

Profile menu › Settings opens `/settings/profile`. Profile and Account changes are saved with the "Save" button;
the other tabs save as you go.

### PRO-001 · Open Settings
- User: Free
- Steps: 1. Profile menu (top right) › Settings.
- Expected: Only the Settings dialog opens, on "Profile", with tabs Profile, Social & privacy, Account,
  Subscription, Notifications, Language, Appearance. The address is `/settings/profile`.

### PRO-002 · Tabs have their own address
- User: Free
- Steps: 1. Click each tab. 2. Reload on "Account".
- Expected: The address changes to `/settings/<tab>`; after reload the Account tab is open.

### PRO-003 · Close Settings
- User: Free
- Steps: 1. Click Close (×) or press Escape.
- Expected: The dialog closes and you are back in the app.

### PRO-004 · Change name
- User: Free
- Steps: 1. Change Name to "Free Tester 2". 2. Save.
- Expected: "Profile updated." The new name is in the profile menu and reports.

### PRO-005 · Name can't be empty
- User: Free
- Steps: 1. Clear Name. 2. Save.
- Expected: An error next to Name; nothing is saved.

### PRO-006 · Change date of birth
- User: Free
- Steps: 1. Set a new date of birth. 2. Save.
- Expected: Saved. The age bracket on your community card (Social & privacy preview, if shown) follows the new date.

### PRO-007 · News subscription
- User: Free
- Steps: 1. Tick "Send me CoreSync news". 2. Save. 3. Reopen Settings.
- Expected: The box stays ticked. Untick and save: it stays unticked.

### PRO-008 · Change email: asks you to confirm it's you
- User: a new account
- Steps: 1. Change Email to a new address. 2. Save.
- Expected: A "Confirm it's you" dialog asks for your password before anything changes.

### PRO-009 · Change email: pending until confirmed
- User: a new account (after PRO-008)
- Steps: 1. Enter the password › Confirm.
- Expected: "Waiting for you to confirm <new address>." with "Cancel change". You still log in with the old address.
  Mailpit: a link to the new address, and a notice to the old address.

### PRO-010 · Confirm the new email
- User: the account from PRO-009
- Steps: 1. Open the link sent to the new address.
- Expected: "Your new email address is confirmed and now in use." You now log in with the new address. The inbox
  shows "Your email address was changed".

### PRO-011 · Cancel an email change
- User: a new account with a pending change
- Steps: 1. Click "Cancel change".
- Expected: "Email change cancelled." The pending line disappears; the link in the email no longer works.

### PRO-012 · Undo from the old address
- User: a new account with a confirmed email change
- Steps: 1. In the email sent to the old address, use the "this wasn't me" link.
- Expected: The account switches back to the old address and you are asked to secure the account.

### PRO-013 · Upload a profile picture
- User: Free
- Steps: 1. "Upload a picture" › choose a JPEG under 2 MB. 2. Check the preview. 3. "Save picture".
- Expected: "Preview of your new picture" appears; then "Picture saved." The header shows the picture.

### PRO-014 · Wrong picture type
- User: Free
- Steps: 1. Upload a GIF or PDF.
- Expected: "Use a JPEG, PNG or WebP picture."

### PRO-015 · Picture too large
- User: Free
- Steps: 1. Upload a 5 MB JPEG.
- Expected: "That picture is larger than 2 MB."

### PRO-016 · Remove the picture
- User: Free (has a picture)
- Steps: 1. "Remove".
- Expected: "Picture removed." The header shows your initial again.

### PRO-017 · Unsaved changes are dropped on close
- User: Free
- Steps: 1. Change Name. 2. Close without saving. 3. Reopen.
- Expected: The old name is shown.
