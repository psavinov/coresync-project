# 22 · Time zones and dates

CoreSync keeps action times as wall-clock times in the user's time zone. The browser sends its zone with every
request; reminders and other scheduled emails use the zone saved on the account. Change the zone with your OS
settings, or in Chrome DevTools › More tools › Sensors › Location (time zone override).

### TZ-001 · "Today" is the local day
- User: Free in a far time zone (Pacific/Auckland) when Europe/Madrid is still on the day before
- Before you start: an action dated today (Auckland date)
- Steps: 1. Open Today.
- Expected: The action is listed under "Due today"; checking it in counts for today ("1 of 1 done today").

### TZ-002 · The account remembers the time zone
- User: a new account, browser in America/New_York
- Steps: 1. Log in. 2. Change the browser zone to Asia/Tokyo and reload.
- Expected: Without any setting to change, the account's time zone follows the browser: America/New_York after
  step 1, Asia/Tokyo after step 2 (check with an admin, or through TZ-003's reminder time).

### TZ-003 · Reminder at the local time
- User: Free, browser in America/New_York
- Steps: 1. Add an action for tomorrow at 10:00 with "More options" › "Notify me". 2. Wait for the reminder
  (or ask an admin to read the reminder schedule).
- Expected: The reminder is due at 10:00 New York time, not 10:00 in the server's default zone.

### TZ-004 · A late check-in counts for that day
- User: Free with a daily action, at 23:50 local time
- Steps: 1. Mark the action done. 2. Wait until 00:10 and reload Today.
- Expected: Before midnight: "1 of 1 done today". After midnight the action is open again for the new day, and the
  streak still counts yesterday.

### TZ-005 · Dates in the user's language
- User: Advanced with two saved reports, language Spanish, then Russian
- Steps: 1. Open Report › Compare reports (Advanced) and look at the dates in the lists.
- Expected: Dates in the compare lists use the language's order: "14/12/2026" in Spanish, "14.12.2026" in Russian
  (English: "12/14/2026").
