# 07 · Goals

A value's goal tree (`/app/values/<id>`), the goal editor and the goal page (`/app/goals/<id>`).

### GOAL-001 · Goal tree of a value
- User: Free (account has data)
- Steps: 1. Values › open a value.
- Expected: "Goals for <value>" lists its goals with a status (On track, Overdue or Achieved) and "<n> actions".

### GOAL-002 · Empty goal tree
- User: Free
- Steps: 1. Open a value with no goals.
- Expected: "No goals here yet. Create your first one!" and "Add a goal".

### GOAL-003 · Create a goal
- User: Free
- Steps: 1. "Add a goal". 2. Goal: "Run a 10k". 3. "More options" › Importance 4. 4. Save.
- Expected: "New goal" editor on one page (no tabs): Goal, Targets (Minimum), then "More options". The goal appears in
  the tree.

### GOAL-004 · Goal needs a description
- User: Free
- Steps: 1. Add a goal with an empty Goal field › Save.
- Expected: "Describe your goal." Save is refused.

### GOAL-005 · Duplicate goal name
- User: Free (has "Run a 10k")
- Steps: 1. Add another goal "run a 10k" to the same value.
- Expected: "You already have a goal with this name."

### GOAL-006 · Deadline
- User: Free
- Steps: 1. Edit a goal › "More options" › tick "Set a deadline" › pick a date 3 weeks ahead › Save.
- Expected: The help reads "A deadline turns a wish into a plan…". The goal page shows "Due in 21 days".

### GOAL-007 · Overdue goal
- User: Free
- Steps: 1. Give a goal a deadline in the past.
- Expected: The tree shows "Overdue"; the goal page shows "Overdue by <n> days".

### GOAL-008 · Targets: minimum, target, stretch
- User: Free
- Steps: 1. Edit a goal. 2. Under Targets fill Minimum "5k in 35 min". 3. Click "Add Target and Stretch". 4. Fill
  Target "10k in 60 min", Stretch "10k in 50 min". 5. Save.
- Expected: Field hints read "The least you'd be happy with.", "What success looks like.", "Your best-case result.".
  The goal page's "Targets" ladder shows all three.

### GOAL-009 · Edit a goal
- User: Free
- Steps: 1. Goal card › "Edit goal" › change the name › Save.
- Expected: The editor is pre-filled; the new name shows everywhere (tree, sidebar, goal page title, browser tab).

### GOAL-010 · Delete a goal
- User: Free
- Steps: 1. Goal card › "Delete goal" › confirm (on the goal page: the "⋯" menu next to "Edit goal" › "Delete goal").
- Expected: "Deleted '<goal>'." with Undo. Its actions disappear from Today.

### GOAL-011 · Sub-goal
- User: Free
- Steps: 1. Goal card › "Add sub-goal" › "Half marathon training" › Save.
- Expected: The sub-goal appears under its parent; the parent shows "Show sub-goals of <goal>" / "Hide sub-goals of
  <goal>".

### GOAL-012 · Expand and collapse all
- User: Free (goals with sub-goals)
- Steps: 1. "Collapse all". 2. "Expand all".
- Expected: All sub-goal lists close, then open.

### GOAL-013 · Mark achieved (no sub-goals)
- User: Free
- Steps: 1. Goal card › "Mark as achieved".
- Expected: The goal shows "Achieved". "Mark as not achieved" reverses it.

### GOAL-014 · Mark achieved with sub-goals
- User: Free (goal with sub-goals)
- Steps: 1. "Mark as achieved" on the parent.
- Expected: "Mark sub-goals as achieved too?" with "Yes, all of them" and "Only this goal". Each choice does what it
  says.

### GOAL-015 · Hide achieved goals
- User: Free
- Steps: 1. Tick "Hide achieved goals".
- Expected: Achieved goals disappear from the tree; if all are achieved: "All goals here are achieved."

### GOAL-016 · Goal page
- User: Free
- Steps: 1. Click a goal.
- Expected: `/app/goals/<id>` with "Back to <value>", the targets ladder, sub-goals ("No sub-goals yet." if none) and
  the deadline line.

### GOAL-017 · "Need inspiration?" shows goal ideas
- User: Free
- Steps: 1. Open a catalogue value (e.g. Health) › "Add a goal". 2. Click "Need inspiration?".
- Expected: Up to 5 ideas for this value appear in a framed panel under the button with "Pick an idea to fill in the
  form…". The button looks pressed and its arrow points up.

### GOAL-018 · Picking an idea fills the form
- User: Free
- Steps: 1. In the ideas pick one.
- Expected: Title, targets ("From … to …"), importance and deadline are filled; you can change them before saving.

### GOAL-019 · Hiding ideas
- User: Free
- Steps: 1. Open ideas. 2. Click "Hide ideas" in the panel. 3. Open again and click the "Need inspiration?" button.
- Expected: Both close the panel; the button returns to its normal look with the arrow pointing down.

### GOAL-020 · Dismiss an idea
- User: Free
- Steps: 1. Click the × "Not relevant: <idea>".
- Expected: That idea disappears and isn't suggested again for this value.

### GOAL-021 · More ideas
- User: Advanced
- Steps: 1. Open ideas for a catalogue value with many ideas. 2. "Show more".
- Expected: More ideas load (Advanced and Premium aren't limited to 5).

### GOAL-022 · AI goal ideas (Premium)
- User: Premium with "Get AI suggestions" on (Settings › Social & privacy)
- Steps: 1. Add a goal › "Need inspiration?".
- Expected: Besides catalogue ideas there is an "AI goal ideas for this value" list marked "AI suggestion", with a
  "First step: …" hint, and "Was this helpful?" buttons.

### GOAL-023 · "Improve with AI"
- User: Advanced with "Get AI suggestions" on
- Steps: 1. Add a goal "get fit". 2. Click "Improve with AI".
- Expected: "Drafting…", then a sharper goal draft with targets and "Starter actions you could add after saving:".
  "Use this draft" fills the form; "Dismiss" closes it.

### GOAL-024 · "Improve with AI" hidden without opt-in
- User: Advanced with "Get AI suggestions" off
- Steps: 1. Open the goal editor.
- Expected: No "Improve with AI" button.

### GOAL-025 · "Improve with AI" on Free too
- User: Free with "Get AI suggestions" on
- Steps: 1. Open the goal editor.
- Expected: An "Improve with AI" button (Free has 3 AI drafts a day).

### GOAL-026 · AI daily quota (Free 3)
- User: Free with AI on
- Steps: 1. Use "Improve with AI" on 4 different goal texts.
- Expected: The first 3 work. The 4th shows "AI drafts per day: you've used all 3 for now. More from <time>." with a
  link to the plans (no upgrade button during the beta). Advanced stops after 10, Premium after 30.

### GOAL-027 · Rate an AI draft
- User: Premium with AI on
- Steps: 1. Get an AI draft. 2. Click "Helpful".
- Expected: "Thanks for the feedback." The buttons can't be clicked again for this draft.

### GOAL-028 · Goal page header and actions
- User: Free (account has data)
- Steps: 1. Open a goal page.
- Expected: "‹ Back to <value>", the goal title, then one outlined "Edit goal" button, a plain "Mark as achieved" and a
  "⋯" menu (with "Delete goal"). No filled blue button in the header. Sections are "Targets" and similar headings.

### GOAL-029 · Empty target level
- User: Free with a goal that has only Minimum filled
- Steps: 1. Open the goal page. 2. Click "Add a target" on the Target level.
- Expected: Target and Stretch levels show only their name and "Add a target" in a dashed box (no "No target set
  yet.", no empty actions list). The click opens the goal editor with the target fields shown.

### GOAL-030 · Editor remembers "More options"
- User: Free
- Steps: 1. Edit a goal and open "More options". 2. Close. 3. Edit another goal.
- Expected: "More options" is open again. Closed, it reads "Importance (<n> of 5) and deadline".

### GOAL-031 · "Improve with AI" understands meaning, not only words
- User: Advanced with "Get AI suggestions" on, Health and Financial freedom values (from the catalogue)
- Steps: 1. Add a goal "Fewer beers" under Health. 2. "Improve with AI". 3. In Spanish: "Menos cervezas" (Health);
  in Russian: "Закрыть кредиты" (Financial freedom).
- Expected: The draft says "Based on the idea “Drink less alcohol” from our library" ("Beber menos alcohol",
  "Выплатить долги") with its targets and starter actions, though the draft shares no word with it. A goal nothing in
  the library fits ("Learn Python" under Health) still gets the generic weekly targets.

### GOAL-032 · AI goal ideas for a custom value borrow the nearest library goals
- User: Premium with AI on, a custom value "Rest and recovery" (not from the catalogue)
- Steps: 1. Add a goal › "Need inspiration?".
- Expected: The "AI goal ideas for this value" list starts with up to two library goals close in meaning (e.g. a
  sleep or energy goal) with their targets, then the usual ideas (a regular time, learn, share…); never one already
  shown as a catalogue idea above.

### GOAL-033 · Without meaning-based matching nothing breaks
- User: Admin (flag), then Advanced with AI on
- Steps: 1. Admin › Flags: turn `ai_semantic` off. 2. Repeat GOAL-031 step 1–2.
- Expected: "Improve with AI" still answers, with the generic weekly targets (word overlap only). Turning the flag
  back on restores GOAL-031.

### GOAL-034 · A goal counted in numbers
- User: Free with a goal that has a daily action
- Steps: 1. Edit the goal › "Count it in numbers", count "runs", Minimum 1, Target 20 › Save. 2. On Today click Done on
  the action. 3. Open the goal again.
- Expected: The goal page says "0 of 1 runs", then "1 of 20 runs" with Minimum reached by itself. There are no "Mark …
  reached" buttons. Undoing the check-in takes it back.

### GOAL-035 · Different amounts per action
- User: GOAL-034
- Steps: 1. Edit the action: "Each time adds (runs)" 5 › Save. 2. Check it in on another day.
- Expected: The new check-in adds 5; the earlier one still counts 1.

### GOAL-036 · Mistakes in the numbers
- User: GOAL-034
- Steps: 1. Edit the goal: Target lower than Minimum › Save. 2. Empty all numbers › Save. 3. "abc" as a number › Save.
- Expected: "This number must be higher than the level before.", "Enter a number for at least one level.", "Enter a number
  above 0."; nothing is saved. "7,5" and "7.5" both work.
