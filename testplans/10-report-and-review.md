# 10 · Report, weekly review, history and compare

`/app/report`, `/app/review`, `/app/report/history`.

### REP-001 · Report summary
- User: Free (account has data)
- Steps: 1. Click "Report".
- Expected: "Summary" with "Alignment <score> out of 100", a trend line ("Up/Down <n> since <date>", or "Your trend
  shows after your first weekly report."), "Follow-through <done> of <expected> done" and "Next steps".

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
  a short explanation, and a "Check-ins, 8 weeks" sparkline.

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
- Steps: 1. Look at "Why it changed".
- Expected: "Score +<n> since <date>" and lines such as "You added 1 goal." or "<value>: Needs attention → Aligned".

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
- Expected: "Review done — Your review is saved as a report, so you can compare weeks." "Open the report" and "Start
  again" work.

### REP-025 · Review survey
- User: Free (first finished review)
- Steps: 1. Finish a review.
- Expected: "How useful was this weekly review?" 1–5 scale with "Not now" (see 17-help-feedback-surveys).

### REP-030 · History
- User: Free with 2+ finished reviews
- Steps: 1. Report › "History".
- Expected: A chart over time with "Overall", "Importance share" and "Effort share"; markers for "Goal achieved" and
  "Value added"; a data table (Date, Events). "Back to the report" works.

### REP-031 · History limit on Free
- User: Free with more than 4 saved reports or reports older than 30 days
- Steps: 1. Open History.
- Expected: Only the latest 4 reports within 30 days; a note "Saved reports: up to 4 on your plan." with a link to
  the plans.

### REP-032 · Compare reports (paid)
- User: Advanced with 2+ saved reports
- Steps: 1. Report › "Compare reports". 2. Choose From and To reports.
- Expected: Options read "<date> · <saved|weekly|weekly review> · score <n>". The result lists score and status
  changes, "Values added: …", "<n> goals added/achieved".

### REP-033 · Compare the same report
- User: Advanced
- Steps: 1. Choose the same report in From and To.
- Expected: "Choose two different reports."

### REP-034 · Compare not on Free
- User: Free
- Steps: 1. Open Report.
- Expected: Instead of the compare tool: "Comparing reports is available on Advanced." with "See what each plan
  includes".

### REP-035 · Automatic weekly report (paid)
- User: Advanced
- Before you start: Ask the developer to run the weekly report job on the local stack (or wait for Sunday's run).
- Steps: 1. Open the inbox.
- Expected: "Your weekly report is ready" and a "weekly" entry in History. Free accounts don't get it.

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
  review", "History" and "Save as PDF" in the header, nothing wrapping. Under "Next steps" only the first step's
  button is filled blue; the others are outlined.
