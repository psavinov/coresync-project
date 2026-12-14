# 23 · Errors, conflicts and recovery

What the app says when something goes wrong, and that nothing you typed is lost. Server and network failures can
be simulated in Chrome DevTools › Network (Offline, or "Block request URL").

### ERR-001 · Server error while saving
- User: Free
- Before you start: the API answers 500 to saving a value (blocked/forced in DevTools)
- Steps: 1. Add a value "Music" › Save.
- Expected: "Something went wrong on our side. Please try again." The editor stays open with "Music" still in it.

### ERR-002 · No connection while saving
- User: Free
- Steps: 1. Open "Add a value", type "Music". 2. Go offline. 3. Save.
- Expected: "We can't reach CoreSync. Please check your connection and try again." The editor stays open with the
  text; after going online, Save works.

### ERR-003 · Edited on another device
- User: Free (account has data), two browser tabs or devices
- Steps: 1. In both, open the same goal and "Edit goal". 2. In the first, rename it and save. 3. In the second,
  change the name and save.
- Expected: The second save is refused with "Changed on another device" and a "Reload" button; the second tab's
  typed name is still in the editor until you reload. After "Reload" the first tab's name shows.

### ERR-004 · Too many requests
- User: Free
- Before you start: the API answers 429 (forced in DevTools)
- Steps: 1. Save any change.
- Expected: "Too many attempts. Please wait a moment and try again."

### ERR-005 · Link to a deleted goal
- User: Free (account has data)
- Steps: 1. Copy a goal's address. 2. Delete the goal. 3. Open the copied address.
- Expected: A clear message that the goal can't be found (it may have been deleted) with a way back to Values; no
  blank page and no endless loading.

### ERR-006 · Emails bouncing
- User: Free whose email address bounced (support can mark it)
- Steps: 1. Open the app.
- Expected: A banner "Emails to <email> are bouncing. Update your email so you don't miss password resets and
  reminders." with "Update email", which opens Settings › Profile.

### ERR-007 · Unknown page inside the app
- User: Free
- Steps: 1. Open `/app/nothing-here`.
- Expected: "Page not found" with a link home (same as PUB-020), not an empty app screen.
