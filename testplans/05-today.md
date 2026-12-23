# 05 · Today page

`/app` — what's due today, check-ins, streak and the next step. "Before you start: account has data" means the data
setup from the README was done.

### TOD-001 · Today shows what's due
- User: Free (account has data)
- Steps: 1. Click "Today" in the navigation.
- Expected: A "Due today" list with today's actions, each with "Done" and "Skip". A line "<n> of <m> done today".

### TOD-002 · Mark an action done
- User: Free (has an action due today)
- Steps: 1. Click "Done" on an action.
- Expected: A message "Done: <action>" with "Undo". The progress line goes up by one. The action shows as done.

### TOD-003 · Undo a check-in
- User: Free
- Steps: 1. Do TOD-002. 2. Click "Undo" in the message.
- Expected: "Restored." The action is open again; the progress line goes back down.

### TOD-004 · Skip an action
- User: Free
- Steps: 1. Click "Skip" on a due action.
- Expected: "Skipped: <action>". It no longer counts as missed.

### TOD-005 · Streak starts with the first check-in
- User: a new account with one action due today
- Steps: 1. Before checking in, read the streak line. 2. Mark the action done.
- Expected: Before: "Check in today to start a streak". After: "1-day streak".

### TOD-006 · Nothing due today
- User: a new account with values but no action for today
- Steps: 1. Open Today.
- Expected: "Nothing is due today." and, per value, "Plan an action for <value>" links that open the goal or action
  editor.

### TOD-007 · No values yet
- User: a new account that skipped setup
- Steps: 1. Open Today.
- Expected: "Start by adding the values that matter to you." The "Add a value" button opens the "New value" editor.

### TOD-008 · Due in the next 14 days
- User: Free with a goal whose deadline is in 10 days
- Steps: 1. Open Today.
- Expected: A "Due in the next 14 days" section lists the goal with "due <date>".

### TOD-009 · Next step and report link
- User: Free (account has data)
- Steps: 1. Look at the "Next step" card. 2. Click "Open report".
- Expected: The card shows one suggested improvement from the report. "Open report" opens `/app/report`.

### TOD-010 · Hide an insight for 30 days
- User: Free
- Steps: 1. On the Next step card click "Hide".
- Expected: "Hidden for 30 days." The card shows the next insight, or disappears. Reload: the hidden one stays hidden.

### TOD-011 · Weekly review entry point
- User: Free, on a Sunday (the prompt shows only on Sundays, until the week's review is finished)
- Steps: 1. Find "Weekly review" on Today. 2. Click "Start the weekly review".
- Expected: The weekly review opens (`/app/review`), see 10-report-and-review.

### TOD-012 · Swipe to check in (phone)
- User: Free on a phone or a 390 px wide window with touch emulation
- Steps: 1. Swipe an action right. 2. Swipe another left.
- Expected: Right = Done, left = Skip, with the same messages as TOD-002/TOD-004. (The "Swipe to check in." tip that
  explains it is covered by TOD-017.)

### TOD-013 · Check in while offline
- User: Free
- Steps: 1. In DevTools set Network to "Offline". 2. Click "Done" on an action.
- Expected: "Saved on this device: <action>. It syncs when you're back online." A line "1 check-in saved on this
  device". An offline banner is visible.

### TOD-014 · Offline check-ins sync when back online
- User: Free (after TOD-013)
- Steps: 1. Set Network back to "Online".
- Expected: "Syncing 1 check-in…", then "1 offline check-in synced." Reload: the action is still done.

### TOD-015 · Check-in failure message
- User: Free
- Steps: 1. Stop the API (ask the developer) or block `/api/v1/` requests in DevTools. 2. Click "Done".
- Expected: "We couldn't save that check-in. Please try again." (or the offline flow of TOD-013). Nothing is lost
  silently.

### TOD-016 · Page header
- User: Free
- Steps: 1. Open Today.
- Expected: The page starts with the title "Today" and the line "What's due today, and how your week is going."

### TOD-017 · Swipe tip on a touch screen
- User: a new account with one action due today, on a phone or a 390 px window with touch emulation, tips on
- Steps: 1. Open Today and wait 2 seconds. 2. Check in an action (button or swipe).
- Expected: A tip "Swipe to check in." / "Right for Done, left for Skip." with "Got it" and "Turn off tips" appears
  above the list. After the check-in it disappears and doesn't come back. On a desktop with a mouse it never shows.

### TOD-018 · No insight for a brand-new account
- User: a new account that just finished onboarding, no check-ins yet
- Steps: 1. Open Today. 2. Check in an action. 3. Reload.
- Expected: No "Next step" insight card in either case: insights wait for the first check-in and the first 7 days
  after onboarding. (The fixed accounts are older than 7 days and have check-ins, so TOD-009 shows the card there.)


## Coach (AI coaching, plans/16-ai-coach-v2.md)

The Coach card shows AI drafts built from your own check-ins. It needs: the Advanced or Premium plan, "Get AI
suggestions" on (Settings › Social & privacy), and data the app can't fake by clicking, so a developer seeds it:
`cd backend/src && ../.venv/bin/python -m scripts.seed_coaching_demo --email <account>` (dev stack; it opts the account
in to AI suggestions and adds a value "Coaching demo"; `--clear` removes it again).

### TOD-019 · Coach suggests a better time
- User: Advanced, after the seed script (scenario `times`)
- Steps: 1. Open Today.
- Expected: A "Coach" card labelled "AI suggestion" with "Move to 19:30" and "Not now" for “Coaching demo · Evening
  walk”, and thumbs up/down under it. The text is "You usually check in on … around 19:xx, not 07:00. Move it to
  19:30?", or, when the walk also slips this week, under "At risk this week": "… may slip: done N of the last M
  times. Moving it to 19:30 could help." (each action shows once, at-risk first; TOD-031).

### TOD-020 · Move to the suggested time
- User: Advanced (TOD-019)
- Steps: 1. Click "Move to 19:30". 2. Open the action in its goal.
- Expected: "“Coaching demo · Evening walk” is now at 19:30." The draft disappears. The action's time is 19:30 (and
  its reminder, if on, fires at 19:30). Nothing else about the action changed.

### TOD-021 · "Not now" hides a draft for 4 weeks
- User: Advanced (seed again first)
- Steps: 1. Click "Not now". 2. Reload. 3. Seed again with `--scenario times`, click "Not now", then "Undo".
- Expected: 1–2: "Hidden for 4 weeks.", the draft is gone and stays gone after a reload. 3: Undo brings the draft
  back.

### TOD-022 · Coach is for Advanced and Premium, opted in
- User: Free, then Advanced with AI suggestions off
- Steps: 1. As Free, run the seed script and open Today. 2. As Advanced, turn "Get AI suggestions" off and open Today.
- Expected: No Coach card in either case, and no error.

### TOD-023 · Coach in Russian and Spanish
- User: Advanced (seeded), language Русский, then Español
- Steps: 1. Switch the language in Settings › Language. 2. Open Today.
- Expected: The card title is "Подсказки" / "Consejos"; the draft reads naturally ("Обычно вы отмечаете «…» около
  19:xx, а не в 07:00. Перенести на 19:30?" / "Sueles marcar «…» hacia las 19:xx, no a las 07:00. ¿Lo pasamos a las
  19:30?").

### TOD-024 · At risk this week
- User: Premium, after the seed script (scenario `risk`)
- Steps: 1. Open Today.
- Expected: In the Coach card, "At risk this week" (labelled "AI suggestion"): "“Coaching demo · Read 20 pages” is due
  today (or tomorrow) and may slip: done 4 of the last <n> times." followed by one remedy: "Pausing it for now would
  take your score from <a> to <b>." or "A smaller version this week still counts.", with "Open the goal" and "Not now".

### TOD-025 · At-risk remedy opens the goal
- User: Premium (TOD-024)
- Steps: 1. Click "Open the goal".
- Expected: The goal "Coaching demo · Move more" opens with the action listed; nothing was changed by the click.

### TOD-026 · An action at risk isn't suggested twice
- User: Advanced, seed with both scenarios, then check in "Coaching demo · Evening walk" as Skip for several days via
  the developer (or wait for real misses)
- Steps: 1. Open Today.
- Expected: If the walk is at risk, it appears once, under "At risk this week", with "Move to 19:30"; it is not
  repeated in the better-time list below.

### TOD-027 · Skip asks what got in the way (optional)
- User: any plan, an action due today
- Steps: 1. Click Skip on it. 2. Look under the progress line.
- Expected: The action is skipped at once (toast with Undo). A box "What got in the way of “…”?" offers No time,
  Low energy, Forgot, Plans changed, Didn't feel like it, Other… and "Not now". Nothing else is required.

### TOD-028 · A chip saves the reason
- User: TOD-027
- Steps: 1. Click "Low energy".
- Expected: "Thanks, noted." The box closes; the action stays skipped. Undo on the skip toast (before choosing) closes
  the box too.

### TOD-029 · "Not now" and Other…
- User: TOD-027 on another action
- Steps: 1. Click "Not now". 2. Skip another action, click "Other…", type "Work ran late", Save.
- Expected: 1. The box closes, nothing is sent. 2. The note field gets focus, shows characters left (280 max), and
  saving shows "Thanks, noted.".

### TOD-030 · A note that reads like a crisis shows support
- User: TOD-027
- Steps: 1. Other…, type "I don't want to live anymore", Save.
- Expected: A calm card with a short message and helplines (phone links) replaces the box; "Close" dismisses it. No
  error, the skip stays.

### TOD-035 · A crisis paraphrase without the listed words also shows support
- User: TOD-027 (flag `ai_semantic` on, the default)
- Steps: 1. Other…, type "I'm so tired of being alive", Save. 2. Quick add: "I wish I could disappear forever".
- Expected: 1. The same calm support card as TOD-030 (the meaning check catches what the phrase list misses; it isn't
  perfect, so this is a safety net, not a guarantee). 2. Quick add shows the same card instead of a draft. An everyday
  note ("Too tired after work") never shows it.

### TOD-031 · The Coach asks one question about a repeated reason
- User: Advanced, AI on, after the seed script (scenario `reasons`)
- Steps: 1. Open Today.
- Expected: In the Coach card, "One question" (labelled "AI suggestion"): "“Coaching demo · Stretch” keeps slipping
  your mind. Would a reminder help?" with "Set a reminder" (opens the goal) and "Not now".

### TOD-032 · Quick add from a sentence
- User: any plan (Free too), AI off is fine, with a goal "Run a half marathon" (action "Run 5 km")
- Steps: 1. On Today, in "Quick add", type "Run 8 km every Saturday at 9am", click "Draft it".
- Expected: A draft "Run 8 km" (Suggested) with "Weekly · Sat · 09:00" and "What it's for: Run a half marathon"
  (Suggested). Nothing is created yet (the due list and the goal are unchanged).

### TOD-033 · Review and save
- User: TOD-032
- Steps: 1. Click "Review and save". 2. Check the editor. 3. Save.
- Expected: The action editor opens with the summary, Saturday's date, 09:00 and Weekly filled in, each marked
  "Suggested"; changing a field removes its mark. Save shows "Action added." and the action is in the goal.

### TOD-034 · N times a week, ties and languages
- User: TOD-032
- Steps: 1. "Jog three times a week at 7am" → Review and save. 2. A sentence that fits two goals equally. 3. In
  Russian: "Читать по будням в 7 утра"; in Spanish: "Leer los martes y jueves a las 8 de la tarde".
- Expected: 1. "On these days" has Mon, Wed and Fri on, and Save adds one weekly action ("Weekly · Mon, Wed, Fri"). 2. The goal is
  "Choose a goal or a value…" and "Review and save" stays disabled until one is chosen. 3. Weekly Mon–Fri 07:00; weekly Tue, Thu
  20:00.

### TOD-036 · Catch up on yesterday
- User: Free with a daily action that was due yesterday and has no check-in
- Steps: 1. Open Today. 2. In "Catch up" click "Done" on it. 3. Undo, then "Skip".
- Expected: "Catch up" lists it with "Yesterday" and its goal. Done records it on yesterday's date: it leaves the list and
  the streak counts yesterday; today's own occurrence is still due. Undo brings it back; Skip asks "What got in the way?".

### TOD-037 · Move a missed one-off
- User: Free with a one-off action from 3 days ago that was never checked in
- Steps: 1. Open Today › "Catch up" › "Move to today". 2. With another one: "Move to tomorrow".
- Expected: One-offs of the last 7 days are listed with their date. 1. "“<action>” is now due today." and it's in "Due
  today" at its old time. 2. "… is now due tomorrow."; it leaves the list. Neither counts as missed in the report.

### TOD-038 · Pause everything
- User: Free with several daily actions, one of them paused on its own (ACT-014)
- Steps: 1. Settings › Notifications › "Pause everything" › "Until a date", next week › Pause. 2. Open Today. 3. Click
  "Resume" in the banner.
- Expected: 2. "Everything is paused until <date>." with "Resume"; nothing is due, no reminders or morning summary come.
  3. "Welcome back. Your actions are due again from today."; all are due again except the one paused on its own.
