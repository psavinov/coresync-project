# 06 · Values

`/app/values` — the values grid, the value editor and the values sidebar.

### VAL-001 · Values grid
- User: Free (account has data)
- Steps: 1. Click "Values" in the navigation.
- Expected: One card per value with its colour, "Importance <n> of 5", "<n> goals" and "This week: <done> of
  <expected> done (<percent>)" (or "Nothing planned this week").

### VAL-002 · Empty state
- User: a new account that skipped setup
- Steps: 1. Open Values.
- Expected: "You have no values yet. Adding one is a great start!" with an "Add a value" button.

### VAL-003 · Add a value from the catalogue
- User: Free
- Steps: 1. "Add a value" (or the "+" button). 2. Keep "Choose from the catalogue". 3. Type "fam" and pick "Family".
  4. Open "More options" and set importance 4. 5. Save.
- Expected: "New value" editor; the search shows matching values. After saving, a "Family" card appears with
  "Importance 4 of 5".

### VAL-004 · Catalogue marks values you already have
- User: Free (has "Family")
- Steps: 1. Add a value › search "family".
- Expected: Family is marked "already added" and can't be picked twice.

### VAL-005 · Catalogue search with no match
- User: Free
- Steps: 1. Add a value › search "zzzz".
- Expected: "No values match. Try another word or add your own."

### VAL-006 · Add your own value
- User: Free
- Steps: 1. Add a value › "Add your own". 2. Name it "Music". 3. Open "More options" and pick a colour. 4. Save.
- Expected: A "Music" card in the chosen colour.

### VAL-007 · Own value needs a name
- User: Free
- Steps: 1. Add your own › leave the name empty › Save.
- Expected: "Enter a name for your value." next to the field and in the summary; focus moves to the field.

### VAL-008 · Duplicate value name
- User: Free (has "Music")
- Steps: 1. Add your own › name it "music".
- Expected: "You already have a value with this name." Save is refused.

### VAL-009 · Custom colour with hex code
- User: Free
- Steps: 1. In the editor open "More options" › "Custom colour". 2. Type `#123` then `#1565C0`.
- Expected: `#123` gives "Enter a 6-digit hex colour like #1565C0."; `#1565C0` is accepted and the preview updates.

### VAL-010 · Low-contrast colour warning
- User: Free
- Steps: 1. Custom colour `#FFFF66`.
- Expected: "Text on this colour is hard to read. Try <suggested colour>." Clicking the suggestion applies it.

### VAL-011 · Field help
- User: Free
- Steps: 1. In the editor click "More about this field" next to Value.
- Expected: A help text appears and the link changes to "Hide help". "Learn more" opens the Help article.

### VAL-012 · Edit a value
- User: Free
- Steps: 1. On a card open the "…" menu › "Edit value". 2. Change the name; open "More options" and change the
  importance. 3. Save.
- Expected: The editor shows the current name, colour and importance. The card updates at once.

### VAL-013 · Delete a value
- User: Free
- Steps: 1. Card menu › "Delete value". 2. Confirm.
- Expected: "Deleted '<value>' and its goals." with "Undo". The card is gone; its goals and actions are gone from
  Today.

### VAL-014 · Undo a delete
- User: Free
- Steps: 1. Do VAL-013. 2. Click "Undo".
- Expected: "Restored." The value comes back with its goals and actions.

### VAL-015 · Reorder values
- User: Free (3+ values)
- Steps: 1. Card menu › "Move down" on the first value. 2. Reload.
- Expected: "Moved <value> to position 2 of <n>." The new order is kept after reload and in the sidebar.

### VAL-016 · Card menu is fully visible
- User: Free
- Steps: 1. Open the "…" menu on the last card in a row.
- Expected: The whole menu is visible (not cut off by the card).

### VAL-017 · Open a value
- User: Free
- Steps: 1. Click a value card (or "Open").
- Expected: `/app/values/<id>` with "Goals for <value>".

### VAL-018 · Values sidebar (desktop)
- User: Free
- Steps: 1. Look at the left sidebar. 2. Click "Show goals of <value>". 3. Click a goal.
- Expected: Values with "<n> goals"; the goals list expands; clicking a goal opens its page.

### VAL-019 · Collapse the sidebar
- User: Free
- Steps: 1. Click "Collapse values sidebar". 2. Reload.
- Expected: The sidebar becomes a narrow rail with coloured markers (hover shows "<value>: <n> goals"). It stays
  collapsed after reload. "Expand values sidebar" restores it.

### VAL-020 · Free plan: 10 values at most
- User: Free (add values until there are 10)
- Steps: 1. Try to add an 11th value.
- Expected: The editor shows "Values: up to 10 on your plan." with "See what each plan includes"; saving is refused.

### VAL-021 · Advanced plan: 25 values at most
- User: Advanced
- Steps: 1. Add values up to 25. 2. Try a 26th.
- Expected: Up to 25 work; the 26th shows the plan limit message with Premium as the upgrade.

### VAL-022 · Premium: no value limit
- User: Premium
- Steps: 1. Add 30 values.
- Expected: All are saved; no limit message.

### VAL-023 · Settings doesn't open the value editor
- User: Free
- Steps: 1. On Values click "Add a value", then close the editor. 2. Profile menu › Settings.
- Expected: Only the Settings dialog opens. No "New value" editor appears.

### VAL-024 · Colour and importance under "More options"
- User: Free
- Steps: 1. Add a value. 2. Look below the name. 3. Click "More options". 4. Close the editor and add another value.
- Expected: Closed, the toggle reads "More options" with the line "Colour and importance (3 of 5)". Opened, it shows
  the colour and importance controls and reads "Fewer options". The next editor opens the same way you left it.

### VAL-025 · New value gets an unused colour
- User: Free with 2 values
- Steps: 1. Add your own value "Music" without opening "More options". 2. Save.
- Expected: "Music" gets a palette colour that none of your other values use.

### VAL-026 · Page header
- User: Free
- Steps: 1. Open Values at 1280 px, then at 375 px.
- Expected: The title "Values" with "What matters to you, most important first." On a desktop an "Add a value" button
  sits in the header; on a phone it's the round "+" button ("Add value") at the bottom instead.
