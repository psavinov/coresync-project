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
- Steps: 1. Add action › tick "Repeat this action" › Repeat "Weekly" › leave "End date (optional)" empty › Save.
- Expected: The action shows "Weekly". It appears on Today on the right weekday each week.

### ACT-004 · A repeating action has no end date unless you give one
- User: Free
- Steps: 1. Tick "Repeat this action", leave "End date (optional)" empty › Save. 2. Edit it › set an End date › Save.
- Expected: Both save. Without an end date it goes on ("Leave it empty to keep going."); with one, that day is its last.

### ACT-005 · Each repeat option
- User: Free
- Steps: 1. Create actions with Daily, Weekly, Every 2 weeks, Monthly, Yearly.
- Expected: Each saves and its label shows correctly on the goal page.

### ACT-006 · Start time and length
- User: Free
- Steps: 1. Add an action with Start time 07:00 and "How long it takes" 30 min.
- Expected: The goal page and Today show "07:00–07:30"; leaving Start time empty when times are required shows "Choose a start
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

### ACT-014 · Pause and resume an action
- User: Free (a daily action)
- Steps: 1. Action menu › "Pause" › "Until I resume" › Pause. 2. Open Today and the report. 3. Action menu › "Resume".
  4. Pause again with "Until a date"; try today's date, then one next week.
- Expected: 1. "“<action>” is paused."; the goal page shows "Paused". 2. It isn't due, sends no reminder and its paused
  days don't lower follow-through. 3. "“<action>” is due again from today."; the paused days still don't count as
  missed. 4. Today: "Choose a day after today."; next week: "Paused until <date>". One-off actions have no "Pause".

### ACT-015 · No Google Calendar option (retired; ACT-016 is gone)
- User: a Google-connected account (any plan)
- Steps: 1. Add action › open "More options".
- Expected: There is no "Add to my Google Calendar" and no Google pop-up. Actions reach a calendar through the private
  link in Settings › Account (see 13-settings-account-security).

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
- Expected: "What will you do?" is the first field. Date is today, Start time 09:00 (the next full hour), "How long it takes" is "Not set".
  "More options" shows "Reminder on" or "Reminder off".

### ACT-023 · Renew an action that has ended
- User: Free (a daily action whose End date was last week)
- Steps: 1. Open Today. 2. Open its goal page. 3. Click "Renew" on either.
- Expected: Today lists it under "Ended recently" (for 14 days) and the goal page says "Ended <date>", both with "Renew".
  After Renew: "“<action>” goes on from today, with no end date."; it's due today, and the days in between don't count as
  missed in the report.

### ACT-024 · A weekly action on several days
- User: Free
- Steps: 1. Add action › Repeat "Weekly". 2. In "On these days" add two more days › Save. 3. Edit it › Repeat "Every 2
  weeks". 4. Try to switch off every day.
- Expected: The start date's weekday is on at first (it follows the date until you choose days). One action is listed:
  "Weekly · Mon, Wed, Fri"; it's due on exactly those days (for "Every 2 weeks" in every other week). The last day
  can't be switched off. "Daily", "Monthly" and "Yearly" have no days.

### ACT-025 · An everyday action without a goal
- User: Free with a value and no goals
- Steps: 1. Open the value. 2. "Everyday actions" › Add action, "Take a walk", Daily › Save. 3. Open Today and click Done.
  4. Back on the value: edit it, pause it, delete it, Undo.
- Expected: The action is listed under "Everyday actions" and due on Today with no goal name. The menu has no "Move to…"
  levels. The report counts it as effort for the value, which is no longer in "values without goals".

### ACT-026 · Quick add without a goal
- User: ACT-025
- Steps: 1. On Today, Quick add "Read every evening at 9pm" › Draft it. 2. Under "What it's for" choose the value in
  "Everyday, no goal" › Review and save › Save.
- Expected: Quick add is there although the user has no goals; the action is in the value's "Everyday actions".

### ACT-027 · Deleting a value takes its everyday actions along
- User: ACT-025
- Steps: 1. Delete the value. 2. Open Today. 3. Undo (within the toast).
- Expected: The action is gone from Today with the value, and back after Undo.
