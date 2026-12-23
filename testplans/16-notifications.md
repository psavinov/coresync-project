# 16 · Notifications

The bell in the header (inbox), live pop-up messages, and emails (Mailpit).

### NOT-001 · Bell with unread count
- User: Free with unread notifications
- Steps: 1. Look at the bell.
- Expected: "Notifications (<n>)" with a number badge.

### NOT-002 · Open the inbox
- User: Free
- Steps: 1. Click the bell.
- Expected: "Notifications" grouped "Today" and "Earlier"; unread ones are marked "(unread)". Empty: "You're all
  caught up."

### NOT-003 · Open one notification
- User: Free
- Steps: 1. Click an unread notification.
- Expected: It is marked read, the count drops by one, and it takes you to the related page (e.g. the report).

### NOT-004 · Mark all read
- User: Free
- Steps: 1. "Mark all read".
- Expected: All become read; the badge disappears.

### NOT-005 · Times are correct
- User: Free
- Steps: 1. Trigger a notification now (e.g. log in from a new browser). 2. Open the inbox.
- Expected: It says "just now" / "1 minute ago" — not "1 hour ago".

### NOT-006 · Live update without reload
- User: Free in two browser tabs
- Steps: 1. In tab B, trigger a notification (e.g. change the password of a new account). 2. Watch tab A.
- Expected: Tab A's bell count rises within seconds, without reloading.

### NOT-007 · Pop-up messages
- User: Free
- Steps: 1. Do something that confirms (save a goal) and something that fails (save with the network offline).
- Expected: A short message appears and disappears on its own; errors include "Error ID: …" so support can find them.

### NOT-008 · Notification texts
- User: various
- Steps: 1. Trigger each event at least once.
- Expected: The inbox uses these texts: "Reminder: <action>", "Your weekly report is ready", "Your plan changed to
  <plan>", "New login from <device>", "Your password was changed", "Your email address was changed", "Two-step
  verification was turned on/off", "New recovery codes were created", "A recovery code was used to log in", "A
  passkey was added/removed", "Today you have <n> actions", "Your community features are available again.", "Someone
  from the community sent you an invite", "<name> sent you a message", "Your AI weekly recap is ready".

### NOT-009 · Plan change notice
- User: Free
- Before you start: An admin changes Free's plan to Advanced and back (see 19-admin, ADM-010).
- Steps: 1. Open the inbox.
- Expected: "Your plan changed to Advanced". The app's limits change without logging out.

### NOT-010 · Morning summary email
- User: Free with actions due today, morning summary on
- Before you start: The morning summary job has run.
- Steps: 1. Check Mailpit and the inbox.
- Expected: "Today you have <n> actions" listing them.

### NOT-011 · Emails have working links and unsubscribe
- User: Free
- Steps: 1. Open several emails in Mailpit (reminder, digest, news). 2. Click their links.
- Expected: Links open the right page in the app. Marketing and digest emails have a working unsubscribe link;
  security emails (password changed, new login) don't.

### NOT-012 · Emails in light and dark mail clients
- User: any
- Steps: 1. In Mailpit view the HTML of several emails; check with dark mode.
- Expected: Logo, text and buttons are readable; nothing broken.

### NOT-013 · Browser notifications: the offer
- User: Free, Chrome or Firefox, a server with `VAPID_PRIVATE_KEY` set (https or localhost)
- Steps: 1. Open the app as a new user and look around. 2. Turn on a reminder for an action and save. 3. "Turn on" in
  the banner, allow in the browser's dialog. 4. As another user: "Not now", then set another reminder.
- Expected: 1. No browser dialog and no banner. 2. A banner: "Get this reminder even when CoreSync is closed?"; still no
  dialog. 3. The dialog opens only now; then "Notifications are on in this browser." 4. The banner never returns.
  Denied in the dialog: "Your browser didn't allow notifications…".

### NOT-014 · A reminder arrives with the app closed
- User: the one with notifications on
- Steps: 1. Have a reminder due in a few minutes and close every CoreSync tab. 2. Tap the notification. 3. Repeat with
  the app open on another page with text typed in a form. 4. Read the reminder in the app within 2 minutes of its time.
- Expected: 1. About 2 minutes after the time, "Reminder: <action>" in your language. 2. Today opens. 3. The open window
  comes to the front and goes to Today; an unsaved form asks first. 4. No browser notification.

### NOT-015 · Settings: this browser, and which ones
- User: Free
- Steps: 1. Settings › Notifications. 2. Turn on "Notifications in this browser". 3. Switch off "Action reminders" in the
  "Browser" column. 4. Quiet hours over the time of a chat message. 5. Turn the switch off. 6. Log out with it on.
- Expected: The switch follows the browser's answer; blocked, unsupported and iPhone browsers say what to do. 3. No
  reminders in the browser, still in the inbox. 4. It arrives when quiet hours end. 5 and 6. Nothing arrives any more;
  after logging in again it works without asking.

### NOT-016 · iPhone and iPad
- User: Free, Safari on iOS 16.4 or newer
- Steps: 1. Set a reminder in Safari. 2. Add CoreSync to the Home Screen, open it there, Settings › Notifications, turn
  the switch on.
- Expected: 1. The banner explains adding CoreSync to the Home Screen; no "Turn on". 2. iOS asks, then a reminder arrives
  on the lock screen.

### NOT-017 · Without a server key nothing is offered
- User: any, a server without `VAPID_PRIVATE_KEY`
- Steps: 1. Set a reminder. 2. Settings › Notifications.
- Expected: No banner, no switch, no "Browser" column.
