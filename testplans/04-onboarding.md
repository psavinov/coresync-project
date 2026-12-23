# 04 · First-run setup wizard

Shown at `/app/welcome` to an account with no values that hasn't finished or skipped the wizard.

### ONB-001 · Wizard opens after sign-up
- User: a new account
- Steps: 1. Sign up (SIGN-001).
- Expected: The page title "Welcome", then "Step 1 of 5" above a 5-part progress bar (first part filled) and the
  step names (Welcome highlighted). "Welcome to CoreSync" with buttons "Let's start" and "Skip setup". On a phone the
  buttons stay at the bottom of the screen while you scroll; on a desktop they sit under the step.

### ONB-002 · Pick values
- User: a new account
- Steps: 1. "Let's start". 2. Pick 3 values from the list (use "Search values" to find one).
- Expected: "What matters most to you?" with "Pick 3 to 5 values". The counter reads "3 picked (3–5)". "Next" is
  enabled.

### ONB-003 · Too few values
- User: a new account
- Steps: 1. At the values step pick only 1 value. 2. Click "Next".
- Expected: "Pick at least 3 values." You stay on the step.

### ONB-004 · Too many values
- User: a new account
- Steps: 1. Try to pick a 6th value.
- Expected: "You can pick up to 5 values for now." The 6th isn't added.

### ONB-005 · Set importance
- User: a new account
- Steps: 1. Continue to "How important is each one?". 2. Set each value from 1 to 5.
- Expected: Each value has a control labelled "Importance of <value>: <number>"; changes are kept when you go Back
  and Next.

### ONB-006 · Pick a goal per value
- User: a new account
- Steps: 1. Continue to "Pick a goal for each value". 2. For one value pick a suggested goal, for one write "My own
  goal", for one choose "Not now".
- Expected: Each choice is accepted. "My own goal" shows a text field "Your goal for <value>".

### ONB-007 · Choose first steps
- User: a new account
- Steps: 1. Continue to "Choose your first steps". 2. Tick two suggested actions. 3. "Finish".
- Expected: "You're all set! Here's your Today page." You land on Today and the picked actions are there.

### ONB-008 · Values, goals and actions were created
- User: the account from ONB-007
- Steps: 1. Open Values.
- Expected: The 3 values with the importance you chose; each has the goal you picked (none for "Not now"); the goals
  have the actions you ticked.

### ONB-009 · Skip setup
- User: a new account
- Steps: 1. On the first step click "Skip setup".
- Expected: You land on Today with "Start by adding the values that matter to you." and an "Add a value" button. Reloading
  doesn't bring the wizard back.

### ONB-010 · Wizard isn't forced again after finishing
- User: the account from ONB-007
- Steps: 1. Log out and log in again. 2. Click "Today" in the navigation.
- Expected: You land on Today, not on the wizard.

### ONB-011 · Back keeps earlier answers
- User: a new account
- Steps: 1. Go to step 4. 2. Click Back twice, then Next twice.
- Expected: Values and importance picked earlier are still selected.

### ONB-012 · Wizard in another language
- User: a new account with the app in Русский
- Steps: 1. Sign up and go through the wizard.
- Expected: All texts, value names and suggested goals/actions are in Russian.

### ONB-013 · Long goal step scrolls to Next
- User: New account
- Before you start: A laptop-sized window (1280 × 720).
- Steps: 1. Pick 4 values that all have suggested goals (e.g. Health, Family, Knowledge, Learning). 2. Next, Next.
  3. On "Pick a goal for each value", scroll down with the mouse wheel or trackpad.
- Expected: The page scrolls; Next and Back can be reached and clicked without using Tab (B-094).

### ONB-014 · Reminder question at the end of setup
- User: two new accounts
- Steps: 1. Go to the last step of the wizard. 2. First account: "Not now", Finish. 3. Second account: "Email me my day
  at", change the time to a few minutes from now, Finish. Have one action due today. 4. Check Settings › Notifications
  and the mailbox of both.
- Expected: Neither answer is selected at first and Finish works without one. 2. Nothing changes in the settings and no
  email comes. 3. "Morning summary" is on at that time, Reminders by email is "At once", and exactly one email with the
  number of actions comes; none on a day with nothing planned.
