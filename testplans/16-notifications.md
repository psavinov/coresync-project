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
  verification was turned on/off", "New recovery codes were created", "A recovery code was used to sign in", "A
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
