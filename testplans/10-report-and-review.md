# 10 · Report, weekly review, history and compare

`/app/report`, `/app/review`, `/app/report/history`, `/app/report/:id` (a saved report), `/app/report/compare`.

### REP-001 · Report summary
- User: Free (account has data)
- Steps: 1. Click "Report".
- Expected: "Summary" with "Alignment <score> out of 100", a trend line ("Up/Down <n> since <date>", or "Your trend
  shows after your first weekly report."), "Follow-through <done> of <expected> done", "Best next move" with one filled button, and "Your values".
  Everything else is under "Details" (REP-055); the cases below assume it is open.

### REP-002 · Report without values
- User: a new account with no values
- Steps: 1. Open Report.
- Expected: "Add a value to get your score." No errors, no fake numbers.

### REP-003 · Next steps
- User: Free with a goal without targets and a goal without actions
- Steps: 1. Open Report.
- Expected: Items such as "1 goal has no clear targets." with a button ("Add targets", "Plan an action"…) that opens
  the right goal or editor.

### REP-004 · Nothing to fix
- User: Free whose goals all have targets, actions and recent check-ins
- Steps: 1. Open Report.
- Expected: "Nothing to fix right now. Nice work!"

### REP-005 · Hide a next step for 30 days
- User: Free
- Steps: 1. Click "Hide" on a next step.
- Expected: "Hidden for 30 days." It's gone after reload too.

### REP-006 · Your values: importance vs effort
- User: Free (account has data)
- Steps: 1. Look at "Your values".
- Expected: Each value shows Importance, Effort, a status (Aligned / Needs attention / Over-invested / No goals) with
  a short explanation, and "<done> of <planned> planned done, 4 weeks" with 8 weekly bars: an outline per planned week
  filled by the share done, a short dash for a week with nothing planned (or "Nothing planned in 4 weeks").

### REP-007 · Goal health checklist
- User: Free with an overdue goal
- Steps: 1. Look at "Goal health".
- Expected: The goal is listed as "past its deadline". "Mark achieved" there gives "'<goal>' is achieved. Well done!".
  With no problems: "All your goals look healthy."

### REP-008 · Focus chart
- User: Free
- Steps: 1. In "Focus" click "Show the numbers".
- Expected: A chart of open goals by importance 1–5; the numbers appear as a table. "Ongoing goals per value" shows
  counts.

### REP-009 · Wins
- User: Free who achieved a goal this month
- Steps: 1. Look at "Wins".
- Expected: The check-in streak and "1 goal achieved in the last <n> days:" with the goal name. Without wins: "No
  goals achieved recently. Every check-in counts."

### REP-010 · How is this calculated?
- User: Free
- Steps: 1. Open "How is this calculated?".
- Expected: "Your score is <n> out of 100.", per value its importance share and effort share, the rules (due-soon
  days, 30-day hiding) and "Calculation version <n>".

### REP-011 · Why it changed
- User: Free with two saved reports and changes between them
- Steps: 1. Look at the summary card under the score.
- Expected: "What moved the score" with "<old> → <new> (+<n>)" and one row per value that moved it by a whole point
  ("Health +9", a bar to the right for up, to the left for down), each with what happened ("importance 3 → 5, 1 goal
  achieved, targets added to 2 goals"); the steps add up to the change. Under "Why it changed": value status lines
  first ("<value>: Needs attention → Aligned"), then lines such as "You added 1 goal." The old "Score +<n> since
  <date>" line no longer repeats the change. Nothing moved a full point → "No value moved the score by a full point."

### REP-012 · Save as PDF
- User: Free
- Steps: 1. Click "Save as PDF".
- Expected: The browser's print dialog opens with a clean report (no header, sidebar or buttons). Saving gives a
  readable PDF.

### REP-013 · Explain a value (AI)
- User: Advanced with AI on
- Steps: 1. In "Your values" click "Explain" on a value.
- Expected: "Explaining…", then a short explanation marked "AI suggestion", with "Hide explanation".

### REP-014 · Explain not offered on Free
- User: Free
- Steps: 1. Open Report.
- Expected: No "Explain" buttons.

### REP-020 · Weekly review: start
- User: Free (account has data)
- Steps: 1. Report › "Weekly review" (or from Today).
- Expected: "Step 1 of 3" "Overdue goals". Back / Next buttons.

### REP-021 · Review: overdue goals
- User: Free with an overdue goal
- Steps: 1. At step 1 choose "Keep for now" on the goal (or change its deadline).
- Expected: The goal is listed with "due <date>". Without overdue goals: "No overdue goals. Great!".

### REP-022 · Review: missed actions
- User: Free with an action missed yesterday
- Steps: 1. Step 2 "Not checked in yet". 2. Mark one "Done", skip another, then "Skip all <n>".
- Expected: Each line reads "<action> · <date>". Done/Skip update at once. Without misses: "Nothing missed. Well
  done!".

### REP-023 · Review: next week's focus
- User: Free
- Steps: 1. Step 3. 2. Tick up to the allowed number of goals.
- Expected: "Pick up to <max> goals to focus on next week." The counter "Focus goals (<n> of <max>)" stops at max.

### REP-024 · Finish the review
- User: Free
- Steps: 1. "Finish review".
- Expected: "Review done — Your review is saved as a report, so you can compare weeks." "Open the report" opens the
  report that was just saved (`/app/report/<id>`, banner "Saved report from <today> (weekly review)"); "Start again"
  works.

### REP-025 · Review survey
- User: Free (first finished review)
- Steps: 1. Finish a review.
- Expected: "How useful was this weekly review?" 1–5 scale with "Not now" (see 17-help-feedback-surveys).

### REP-030 · History
- User: Free with 2+ finished reviews
- Steps: 1. Report › "History".
- Expected: A chart over time with "Overall", "Importance share" and "Effort share"; markers for "Goal achieved" and
  "Value added"; the data table (Date, Events) is open, each date links to that saved report and (paid) each row but
  the oldest has "Compare with the one before". "Back to the report" works.

### REP-031 · History limit on Free
- User: Free with more than 4 saved reports or reports older than 30 days
- Steps: 1. Open History.
- Expected: Only the latest 4 reports within 30 days; a note "Saved reports: up to 4 on your plan." with a link to
  the plans.

### REP-032 · Compare reports (paid)
- User: Advanced with 2+ saved reports
- Steps: 1. Report › "Compare reports" card › "Compare reports". 2. Choose From and To reports.
- Expected: A page of its own (`/app/report/compare?a=…&b=…`, the latest two preselected). Options read
  "<date> · <saved|weekly|weekly review> · score <n>". The result shows the score and follow-through as "<from> →
  <to>" with "Up/Down <n>"; "Value by value" has one row per value with Importance and Effort as "<x>% → <y>%" (hollow
  dot = earlier, filled = later) and a chip for a status change ("Needs attention → Aligned"), "New value" or "Value
  removed"; "What changed" names goals ("Achieved: …", "Added: …", "Removed: …", "Targets added: …"); "Open the
  report from <date>" opens either side. Reload keeps the pair.

### REP-033 · Compare the same report
- User: Advanced
- Steps: 1. Choose the same report in From and To.
- Expected: "Choose two different reports."

### REP-034 · Compare not on Free
- User: Free
- Steps: 1. Open Report.
- Expected: Instead of the compare card: "Comparing reports is available on Advanced." with "See what each plan
  includes". Opening `/app/report/compare` directly shows the same note and loads nothing. History has no compare
  links; a saved report has no "Compare with the previous one".

### REP-035 · Automatic weekly report (paid)
- User: Advanced
- Before you start: Ask the developer to run the weekly report job on the local stack (or wait for Sunday's run).
- Steps: 1. Open the inbox.
- Expected: "Your weekly report is ready" and a "weekly" entry in History. Clicking the inbox line opens that saved
  report (`/app/report/<id>`), not today's live one. Free accounts don't get it.

### REP-036 · AI weekly recap (Premium)
- User: Premium with AI on
- Before you start: The weekly summary job has run.
- Steps: 1. Open Report.
- Expected: "Your week" with what went well, what slipped and "Suggestion: …", marked "AI suggestion". The inbox shows
  "Your AI weekly recap is ready".

### REP-037 · Report header and one main button
- User: Free (account has data)
- Steps: 1. Open Report at 1280 px and 375 px.
- Expected: The title "Report" with "How your effort lines up with what matters to you." and the links "Weekly
  review", "History" and "Save as PDF" in the header, nothing wrapping. Only the "Best next move" button is
  filled blue; all others are outlined.

### REP-038 · Open a saved report
- User: Free with 2+ saved reports (finish the review twice, or save twice via History)
- Steps: 1. History › click a date in the table. 2. "Previous report" / "Next report". 3. "Today's report".
- Expected: Title "Saved report", banner "Saved report from <date> (<saved|weekly|weekly review>)" with "It shows that
  day's numbers and doesn't change when you edit your goals." The score, follow-through, next steps, goal health,
  values and wins are those of that day; there are no Hide, Fix, Mark achieved, Explain or value buttons, and no
  streak. Previous / Next page through the saved reports (the first has no Previous, the latest no Next). "Today's
  report" opens `/app/report`.

### REP-039 · A saved report keeps its names
- User: Free with a saved report
- Steps: 1. Rename one goal and delete another that the saved report lists under "Goal health". 2. Open the saved
  report again.
- Expected: The renamed goal still shows its old name (and links to the goal); the deleted one reads "A goal that no
  longer exists" without a link. The score is unchanged.

### REP-040 · Saved report no longer available
- User: Free
- Steps: 1. Open `/app/report/does-not-exist`. 2. Open the id of another account's report. 3. (Free) Open a report
  that dropped out of the 4 kept ones.
- Expected: Each time: "This report is no longer available. It may be older than your plan keeps, or it was deleted."
  with a "History" button. Nothing of the other account's report is shown (the API answers 404, not 403).

### REP-041 · History by touch and keyboard
- User: Free with 2+ saved reports
- Steps: 1. At 375 px, tap a point on the chart, then drag. 2. At 1280 px, Tab to the chart, press ← → Home End,
  then Enter. 3. Esc.
- Expected: 1. The crosshair and tooltip follow the finger and stay after lifting it; "Open the report from <date>"
  appears under the chart and opens it. The end labels are hidden under 576 px (the legend names the lines).
  2. The chart has a visible focus ring; a screen reader announces it as a slider with "<date>: Alignment <n>,
  Follow-through <n>%"; Enter opens that saved report. 3. Esc clears the selection.

### REP-042 · Notifications open the saved report
- User: Advanced (weekly report) / Premium with AI on (AI recap)
- Steps: 1. Inbox › "Your weekly report is ready". 2. Inbox › "Your AI weekly recap is ready".
- Expected: Both open `/app/report/<id>` of that week's report; with AI on it shows "Your week" stored on that report.
  A notification whose report has expired lands on "This report is no longer available."

### REP-043 · Saved report and compare on a phone, in dark mode, printed
- User: Advanced with 2+ saved reports
- Steps: 1. Open a saved report and the compare page at 375 px and 768 px, light and dark. 2. Save as PDF (browser
  print) on both.
- Expected: Nothing overflows horizontally; dumbbell numbers stay on one line; chips wrap. Dots and lines are visible
  in both themes. The print has no banner buttons and keeps the dots' colours.

### REP-044 · Where the points go
- User: Free with 3+ values, at least one needing attention and one over-invested
- Steps: 1. Open Report. 2. Read "Where the points go" under the score. 3. Click a value name in its list.
- Expected: A bar of 100: the score in blue, then one segment per value that costs points (largest first, in the
  value's colour; over-investment striped), values on track in grey. Text: "<score> of 100. The rest is where effort
  and importance differ:" and lines "<value>: <n> points (less effort than its importance)" / "(more effort than its
  importance)", then "Values on track: <n> points together". The numbers add up to exactly 100 − score. Each value
  card shows the same "−<n> points" next to its status chip (aligned values show none). Clicking a value name scrolls
  to and focuses its card. Score 100 → "Your effort matches what matters to you." and no list. No score yet → no
  bar. The saved report page shows the same bar for that day. Works at 375 px; prints with colours.

### REP-045 · Fewer check-ins than before (RI-001)
- User: Free with two saved reports, the newer one with fewer done check-ins in its 28 days
- Steps: 1. Look at "Why it changed" (or compare the two on a paid plan).
- Expected: "You completed <n> actions in 28 days, <d> fewer than before." (more → "more than before", equal → "the
  same as before"). With no check-ins in either report there is no check-in line at all.

### REP-046 · Your rhythm
- User: Free with repeating actions for 4+ weeks, some days done, some skipped, some not checked in
- Steps: 1. Open Report and scroll to "Your rhythm". 2. Hover a cell (desktop) / read it with a screen reader.
  3. Repeat at 375 px and in dark mode; print.
- Expected: A 12-week grid, weeks as columns starting on the locale's first weekday (Monday in es/ru, Sunday in en-US),
  weekday initials as row headers. Cells: filled = all done, half-filled = partly done, striped = skipped, empty
  outline = not checked in, dashed = today with nothing yet, grey = nothing planned; a legend names them. Each cell
  reads "<date>: <n> of <m> done. <k> skipped." (title on hover, text for screen readers). Under it: "Your strongest
  day is <weekday> (… done); the weakest is <weekday> (…)" (only after 3 weeks of plans), "Most reliable: …",
  "Hardest to keep up: …", "Last 28 days: <x>% done; the 28 days before: <y>%." The grid fits a 375 px screen without
  scrolling the page sideways. No repeating actions → "Your rhythm appears once you plan repeating actions." The
  page no longer requests `/action-logs` (DevTools › Network); Wins' streak matches Today.

### REP-047 · An action planned but never done
- User: Free with a daily action under an open goal that has no check-ins for 4+ weeks
- Steps: 1. Open Report › Next steps. 2. "Change the plan". 3. Back, "Hide".
- Expected: "You planned “<action>” <n> times in 28 days and haven’t done it yet. Change its schedule, make it
  smaller, or drop it." (plus "<k> more actions are in the same spot." when several). "Change the plan" opens that
  goal. Hide removes it for 30 days. Actions with fewer than 4 planned occurrences, or under an achieved goal, are never
  named.

### REP-048 · Biggest moves
- User: Free with ≥ 2 values, one clearly under-invested (high importance, few actions), one over-invested
- Steps: 1. Open Report. 2. Read "Biggest moves" (above Next steps). 3. "Plan it" on the first move, save the action.
  4. Back to Report.
- Expected: Up to three moves, one per value, largest gain first: "Plan one more weekly action for <value>: 72 → 79"
  and/or "Pause “<action>” (<value>) for now: 72 → 76". "Plan it" opens the action editor on the value's most
  important open goal with Repeat = weekly already set; "Open the goal" opens the goal holding the action. After
  saving, the score is the promised number (±1). With a balanced plan: "Your plan and your effort already match…".
  The line "…It isn’t a grade." is always there. Moves never suggest lowering a value's importance.

### REP-049 · Try it yourself (simulator)
- User: Free with ≥ 2 values (beta: every plan; RI-002 may gate it later → "Trying changes in the report" upgrade prompt)
- Steps: 1. Report › "Try it yourself" (collapsed). 2. Change one value's importance, add 1–2 weekly actions to another.
  3. Read the result line with a screen reader. 4. "What to change" links. 5. Reset. 6. Reload Values/Goals.
- Expected: After each change (≈ ⅓ s) "This would make it <x> (now <y>)." is announced (polite), the status column and
  "Where the points go" update. Extra weekly actions are disabled for a value with no open goal. "What to change" lists
  the real edits with links (Values page, action editor pre-set to weekly). Reset restores the controls. Nothing was
  saved (values, goals, actions unchanged). At 375 px each value is a stacked row; the card isn't printed.

### REP-050 · Simulate endpoint safety
- User: API client with a valid token
- Steps: `POST /api/v1/users/<me>/report/simulate` with: 11 changes; type `drop_table`; another user's value id;
  weight 6 or `true`; a 5 KB body; another user's path; 61 requests in a minute.
- Expected: 400 VALIDATION_ERROR with the field named (`changes`, `changes[0].type`, `.value_id`, `.weight`); 413;
  403; 429. A valid request changes no document in any collection.

### REP-051 · Weekly recap
- User: Advanced (automatic weekly report) with ≥ 2 saved reports; one weekly review finished the week before with
  2–3 focus goals; free user with a review snapshot
- Steps: 1. Open the "Your week: …" notification. 2. Go through the cards with Next, then ← →, then swipe on a phone.
  3. Esc. 4. Saved report page › "Play recap". 5. Screen reader on each card; text at 200 %; 320 px; dark mode.
- Expected: The inbox line reads "Your week: <score> out of 100, <done> of <planned> done" and opens
  `/app/report/<id>/recap`. Cards (only those with something to say): Your week (score, change since the report
  before, check-ins of the last 7 days; a worse week is stated plainly, then "One small step below"), Biggest mover
  ("<value> gained/lost n points" or "A steady week…"), Last week's focus ("1 of 2 focus goals moved", each goal with
  done/planned, "achieved", or "no actions yet" + Plan an action), Wins (achieved goals, streak ≥ 2, "Your best score
  so far" only after 4 earlier reports with the same rules), One next step (top insight's button + Start the weekly
  review). A first recap shows Your week and the next step only. "Card n of m" and the step bar; focus moves to each
  card's heading; no timer; Esc returns to the saved report. A hidden or deleted report → "no longer available".
  Editing goals afterwards doesn't change an old recap.

### REP-052 · This week's focus on Today and in the next review
- User: Free, weekly review finished with focus goals in the last 14 days
- Steps: 1. Open Today. 2. Archive one focus goal, reload. 3. Next week, start the weekly review and reach "Focus".
  4. Wait 15 days without a review.
- Expected: "This week's focus" lists the picked goals as links (achieved ones with a check mark read as
  "Achieved:"); the archived one disappears. The next review's focus step starts with last week's open picks ticked
  and "Last week's focus is ticked: keep, swap or drop."; a review already in progress keeps its own picks. After 14
  days without a review the strip is gone.

### REP-053 · The score counts time, mostly what was done
- User: Free with two values of the same importance and no goals
- Steps: 1. Value A: an everyday action of 5 min, Daily. Value B: one of 2 h, Weekly. 2. Open the report. 3. Check in A's
  action for the last week, reload. 4. Open "How is this calculated?".
- Expected: B has more effort than A although it happens less often. After the check-ins A gains (what was done weighs
  75%). The panel says "Effort is time: 75% …, 25% …" and shows hours for each value.

### REP-054 · Reports from before the calculation changed
- User: Advanced with saved reports from before and after December 2026 (calculation 2.0 and 3.0)
- Steps: 1. Open an old report. 2. Open today's report. 3. Open History. 4. Compare an old report with a new one.
- Expected: 1. Its own score, "calculated with an earlier version of the rules", and "half planned … half done" in "How is
  this calculated?". 2. "The calculation has changed since …" instead of a trend. 3. The score line breaks between the
  two; follow-through doesn't. 4. Both scores, no "up / down" and no "What moved the score", with a note.

### REP-055 · One screen first, Details on request
- User: Free (account has data)
- Steps: 1. Open Report on a new device. 2. Open "Details", reload. 3. Close it, "Save as PDF". 4. Give one goal only a
  "Target" level and another no level at all; look at "Goal health".
- Expected: 1. Score, "Best next move" and "Your values"; the rest is closed. The move is the first of "Biggest moves",
  or the first next step when no single change helps, or "Nothing to fix right now. Nice work!". 2. Details holds the
  AI recap, Biggest moves, Next steps, Goal health, Focus, Wins, Your rhythm, "Try it yourself", compare and "How is this
  calculated?", and stays open after the reload. 3. The PDF has all of it; Details is closed again on the next visit.
  4. Only the goal without any level is listed as "missing minimum, target, stretch".
