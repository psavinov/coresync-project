# 08 · Actions, targets ladder and reminders

Actions live on a goal's page (`/app/goals/<id>`), at a target level: Minimum, Target or Stretch.

### ACT-001 · Add a one-off action
- User: Free (goal with targets)
- Steps: 1. Goal page › "Add action for Minimum". 2. "What will you do?" "Buy running shoes", Date tomorrow. 3. Save.
- Expected: "New action" editor. The action is listed under Minimum. Tomorrow it appears on Today.

### ACT-002 · "What will you do?" and date are required
- User: Free
- Steps: 1. Add action with an empty "What will you do?" and no date › Save.
- Expected: "Describe the action." and "Choose a date." in the summary and next to the fields.

### ACT-003 · Repeating action
- User: Free
- Steps: 1. Add action › tick "Repeat this action" › Repeat "Weekly" › End date in 2 months › Save.
- Expected: The action shows "Weekly". It appears on Today on the right weekday each week.

### ACT-004 · Repeating action needs an end date
- User: Free
- Steps: 1. Tick "Repeat this action", leave End date empty › Save.
- Expected: "Choose an end date for the repeating action."

### ACT-005 · Each repeat option
- User: Free
- Steps: 1. Create actions with Daily, Weekly, Every 2 weeks, Monthly, Yearly.
- Expected: Each saves and its label shows correctly on the goal page.

### ACT-006 · Start and end time
- User: Free
- Steps: 1. Add an action with Start time 07:00 and End time 07:30.
- Expected: Times are saved and shown; leaving Start time empty when times are required shows "Choose a start
  time.".

### ACT-007 · Edit an action
- User: Free
- Steps: 1. Action menu "Options for <action>" › Edit › change the summary › Save.
- Expected: The new summary shows on the goal page and Today.

### ACT-008 · Move an action to another level
- User: Free
- Steps: 1. Action menu › "Move to Target".
- Expected: "Moved "<action>" to Target." It's now listed under Target.

### ACT-009 · Delete an action
- User: Free
- Steps: 1. Action menu › Delete.
- Expected: "Deleted "<action>"." with Undo; Undo brings it back.

### ACT-010 · Mark a target level reached
- User: Free
- Steps: 1. On the ladder click "Mark Minimum reached".
- Expected: "Minimum reached" is shown on that level.

### ACT-011 · Ladder information
- User: Free (account has data)
- Steps: 1. Open a goal page.
- Expected: Each level with a target shows its text, its actions (or "No actions at this level.") and the weekly
  check-in counts for the last 4 weeks. A level without a target shows only "Add a target" (see GOAL-029).

### ACT-012 · "Notify me" reminder email
- User: Free
- Steps: 1. Add an action for today, 10 minutes from now, with "More options" › "Notify me" ticked. 2. Wait.
- Expected: Around the start time the inbox shows "Reminder: <action>" and Mailpit has a reminder email.

### ACT-013 · Skip today's reminder
- User: Free (action with reminders)
- Steps: 1. Action menu › "Skip today's reminder".
- Expected: "No more reminders for "<action>" today."

### ACT-014 · Stop reminders
- User: Free
- Steps: 1. Action menu › "Stop reminders". 2. Confirm.
- Expected: "Stop these reminders?" dialog; after confirming "Reminders for "<action>" are off." No further reminder
  emails.

### ACT-015 · Add to Google Calendar
- User: a Google-connected account (any plan)
- Steps: 1. Add action › "More options" › tick "Add to my Google Calendar" › choose a calendar › Save.
- Expected: The Google consent pop-up appears the first time. "Action added to your Google Calendar." The event is in
  that calendar.

### ACT-016 · Google Calendar list fails
- User: any account, with Google blocked in DevTools
- Steps: 1. "More options" › tick "Add to my Google Calendar".
- Expected: "We couldn't load your Google calendars. Please try again later." Saving the action still works without
  the calendar.

### ACT-017 · Suggested actions
- User: Free (every plan has them) (goal from a catalogue value, e.g. Health)
- Steps: 1. Goal page › click "Suggested actions (<n>)".
- Expected: The list opens in a framed panel with a "Hide ideas" link; the button looks pressed and its arrow flips.
  Each idea shows its repeat ("Once", "Weekly"…) and a "+" button.

### ACT-018 · Add one suggested action
- User: Advanced
- Steps: 1. In suggested actions click "+" ("Add: <action>").
- Expected: "Added '<action>'." with Undo; the action appears at that level.

### ACT-019 · Add all minimum actions at once
- User: Advanced
- Steps: 1. At the Minimum level click "Add all <n> minimum actions".
- Expected: "Added <n> actions." Undo removes them all ("Removed again.").

### ACT-020 · Suggested actions on Free
- User: Free
- Steps: 1. Open a goal page of a catalogue value.
- Expected: "Suggested actions (<n>)" like ACT-017; no "Action ideas: available on Advanced." note.

### ACT-021 · Action suggestions while typing
- User: Advanced
- Steps: 1. In the action editor click into "What will you do?".
- Expected: "There are <n> suggestions: type, or press the down arrow." Arrow keys move through them; Enter picks one.

### ACT-022 · New action defaults
- User: Free
- Steps: 1. At 08:20 (any time not on the hour) add an action. 2. Look at date and times.
- Expected: "What will you do?" is the first field. Date is today, Start time 09:00 (the next full hour), End time 10:00.
  "More options" shows "Reminder on" or "Reminder off".
