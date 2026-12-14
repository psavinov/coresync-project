# 17 · Help, feedback and surveys

### FB-001 · Help & feedback menu
- User: Free
- Steps: 1. Profile menu › look for "Help & feedback".
- Expected: "Help center", "Send feedback", "Report a bug", "Request a feature".

### FB-002 · Send feedback
- User: Free
- Steps: 1. "Send feedback". 2. Type a message. 3. "Send".
- Expected: "Send feedback" dialog with "What would you like to tell us?". "Sending…", then "Thank you! We got it
  (ticket <ref>)."

### FB-003 · Report a bug with a screenshot
- User: Free
- Steps: 1. "Report a bug". 2. Describe the problem. 3. Attach a PNG under 2 MB. 4. "Send".
- Expected: The label reads "What happened, and what did you expect?"; "Screenshot (optional)" accepts the PNG. A
  ticket reference is shown.

### FB-004 · Request a feature
- User: Free
- Steps: 1. "Request a feature" › text › Send.
- Expected: "What would help you, and why?"; ticket reference shown.

### FB-005 · Empty message
- User: Free
- Steps: 1. Click "Send" with no text.
- Expected: "Please tell us a bit more."

### FB-006 · Message too long
- User: Free
- Steps: 1. Paste a very long text.
- Expected: "Please keep it under <max> characters."

### FB-007 · Wrong screenshot
- User: Free
- Steps: 1. Attach a GIF, then a 5 MB PNG.
- Expected: "The screenshot must be a PNG, JPEG or WebP image." / "The screenshot must be 2 MB or smaller."

### FB-008 · Change the type inside the dialog
- User: Free
- Steps: 1. Open "Send feedback". 2. Change "What is it about?" to "A bug".
- Expected: The title and the field label switch to the bug versions.

### FB-009 · Help center from the app
- User: Free
- Steps: 1. Help & feedback › Help center.
- Expected: The Help center opens; returning to the app keeps you logged in.

### SUR-001 · NPS survey
- User: Free (active for some days; the survey is shown occasionally)
- Steps: 1. When "How likely are you to recommend CoreSync to a friend?" appears, pick 9.
- Expected: A 0–10 scale labelled "Not at all likely" … "Extremely likely", fully visible below the top bar and
  clear of the values sidebar (B-093); after picking: "Thank you for your feedback!" It doesn't reappear soon.

### SUR-002 · Dismiss a survey
- User: Free
- Steps: 1. When a survey appears click "Not now".
- Expected: It closes and doesn't come back in the same session.

### SUR-003 · Weekly review survey
- User: Free
- Steps: 1. Finish a weekly review.
- Expected: "How useful was this weekly review?" (1–5, "Not useful" … "Very useful").

### SUR-004 · Surveys respect the screen
- User: Free on a phone-sized window
- Steps: 1. Trigger a survey.
- Expected: It doesn't cover the bottom tab bar or the check-in buttons, and can be dismissed with the keyboard.

### TIP-001 · A tip on first use
- User: a new account (finished onboarding), tips on
- Steps: 1. Open Values with 2 or more values. 2. Close the browser, open it again and open Values (the tip shows
  from the second session that opens Values). 3. Wait 2 seconds.
- Expected: A tip "Put first things first." / "Drag a card, or use ⋯ › Move up, to order your values by priority." with
  "Learn more" (opens the Values help page in a new tab), "Got it" and "Turn off tips". "Got it" closes it for good,
  also after reload.

### TIP-002 · At most two tips in one session
- User: a new account, tips on
- Steps: 1. Visit Values, a goal page (edit it once), Map, Community and Settings in turn, dismissing each tip.
- Expected: At most 2 tips appear in this browser session. The rest show in later sessions, one at a time.

### TIP-003 · Turn off tips
- User: a new account on a desktop
- Steps: 1. Open the Map (a tip shows on the first open) and click "Turn off tips". 2. Visit the other pages. 3. Settings › Appearance › "Show all tips again".
- Expected: No more tips; Settings shows "Show tips" off. After "Show all tips again" ("All tips will show again.")
  tips come back.

### TIP-004 · Email-confirm banner doesn't block tips
- User: a new account that hasn't confirmed its email yet
- Steps: 1. On a desktop open the Map (its tip shows on the first open).
- Expected: The "Confirm your email" banner is at the top and a tip still appears. "×" on the banner hides it until
  the browser tab is closed. Only one banner shows at a time (the confirm-email one comes first).

### TIP-005 · Tips fit on a phone in every language
- User: a new account at 375 px, language Russian, then Spanish
- Steps: 1. Open a goal and "Edit goal" (the "Three levels." tip shows in the first goal editor you open).
- Expected: Title, text and all three links are fully visible; nothing overflows or is cut off.
