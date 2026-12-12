# 12 · Settings › Social & privacy

Your community card, who can find you, consents and AI. Changes save on their own ("Saved."). The card on the right
("How others see you") updates as you change things.

### SOC-001 · Tab layout
- User: Free
- Steps: 1. Settings › Social & privacy.
- Expected: "Community visibility", Short bio, "What are you looking for?", Life stage, "Languages you can chat in",
  City, "What your card shows", "Who can invite you", the privacy and AI switches, and the card preview with a
  completeness line.

### SOC-002 · Join the community (setup)
- User: Free (3+ values, not yet in the community)
- Steps: 1. "Join the community". 2. Step 1 "Your consent": accept. 3. Step 2 "What are you looking for?": pick one.
  4. Step 3 "Your card": check it. 5. "Join".
- Expected: "Step <n> of 3" each time; Back/Cancel work. At the end: "You're in. People with similar values can now
  find you." "Show me in “People like you”" is on.

### SOC-003 · Not eligible yet: too few values
- User: Free with only 2 values (delete the others first, then restore them with Undo or re-add them)
- Steps: 1. Open the tab.
- Expected: "Show me in “People like you”" is disabled and "Not available yet" lists "Add at least 3 values (you have
  2)."

### SOC-004 · Not eligible yet: account too new / email not confirmed
- User: a new, unconfirmed account
- Steps: 1. Open the tab.
- Expected: The list includes "Confirm your email address." and "Available 7 days after you join."

### SOC-005 · Under 18
- User: a new account with a date of birth 17 years ago
- Steps: 1. Try to turn on "Show me in “People like you”".
- Expected: Refused with a message that community features are for people aged 18 and over.

### SOC-006 · Matching consent controls discoverability
- User: Free (in the community)
- Steps: 1. Turn off "Use my values and goals to find similar people".
- Expected: "Show me in “People like you”" turns off and can't be turned on until consent is back on. You disappear
  from others' suggestions.

### SOC-007 · Write a bio
- User: Free
- Steps: 1. Type "Morning runner, learning Spanish" in "Short bio". 2. Click outside the field.
- Expected: The counter shows "32/160" while typing. On leaving the field: "Saved." The preview card shows the bio
  (when "Bio" is on under "What your card shows").

### SOC-008 · Bio limit
- User: Free
- Steps: 1. Paste 200 characters into Short bio.
- Expected: Typing stops at 160 characters; counter "160/160".

### SOC-009 · Bio with contact details is refused
- User: Free
- Steps: 1. Bio: "write me at me@example.com". 2. Leave the field.
- Expected: An error under the field: "Your bio can't include offensive words or contact details (email, phone, links,
  handles)." The saved bio isn't changed.

### SOC-010 · Clear the bio
- User: Free (has a bio)
- Steps: 1. Delete all text. 2. Leave the field.
- Expected: "Saved." The card shows no bio; completeness lists "a short bio" again.

### SOC-011 · Completeness hint links to fields
- User: Free with missing items
- Steps: 1. Read "Your card is <n>% complete. Add: …". 2. Click each listed item.
- Expected: Each item is a link that scrolls to and focuses its field (bio, what you're looking for, languages, life
  stage, city). At 100 % the line disappears.

### SOC-012 · What you're looking for
- User: Free
- Steps: 1. Tick "An accountability partner" and "A mentor".
- Expected: Saved; the card lists both.

### SOC-013 · Life stage
- User: Free
- Steps: 1. Choose "Early career". 2. Choose "Prefer not to say".
- Expected: Saved each time; the card shows the stage only when one is set and "Life stage" is shown.

### SOC-014 · Chat languages
- User: Free
- Steps: 1. Tick English and Español.
- Expected: Each language has a small flag; saved; the card lists them.

### SOC-015 · City search
- User: Free
- Steps: 1. City: type "Madri".
- Expected: A list with "Madrid, ES" first; the list ends with "City data: GeoNames (CC BY 4.0)".

### SOC-016 · Choose a city
- User: Free
- Steps: 1. Pick "Madrid, ES".
- Expected: "City saved." and "Your city: Madrid, ES" with "Remove". Your country becomes Spain.

### SOC-017 · City in other spellings
- User: Free
- Steps: 1. Search "Мадрид", then "malaga" (no accent).
- Expected: Madrid and Málaga are found.

### SOC-018 · No matching city
- User: Free
- Steps: 1. Search "zzzz".
- Expected: "No matching city".

### SOC-019 · City search unavailable
- User: Free
- Before you start: Ask the developer to empty the local city list.
- Steps: 1. Search "Madri".
- Expected: "City search isn't available right now." (not "No matching city").

### SOC-020 · Remove city
- User: Free (has a city)
- Steps: 1. "Remove".
- Expected: No city; the card shows none.

### SOC-021 · City only shown in cities with 20+ members
- User: Free in a small city, "City" shown on the card
- Steps: 1. Look at the preview.
- Expected: Only the country is shown, with "Your city has few members yet, so only your country is shown."

### SOC-022 · What your card shows
- User: Free
- Steps: 1. Toggle each of: top values, goal areas, life stage, city, age bracket, bio.
- Expected: The preview adds or removes that item at once; saved.

### SOC-023 · Who can invite you
- User: Free
- Steps: 1. Choose "Nobody". 2. Have Advanced try to invite Free (15-community).
- Expected: Saved. Free isn't offered as invitable / the invite is refused. "Only people in my country" and "Anyone
  I'm suggested to" behave as named.

### SOC-024 · Card preview has no identity
- User: Free
- Steps: 1. Look at "How others see you".
- Expected: A made-up alias (e.g. "Curious Otter"), never your name, email or picture.

### SOC-025 · Analytics consent
- User: Free
- Steps: 1. Toggle "Use my activity to improve CoreSync".
- Expected: "Saved." The choice is kept after reload.

### SOC-026 · AI opt-in
- User: Advanced
- Steps: 1. Turn on "Get AI suggestions".
- Expected: "Saved." The help text shows the daily AI limit (3 for Advanced). "Improve with AI" now appears in the goal
  editor.

### SOC-027 · AI paused
- User: Premium with AI on
- Before you start: Ask the developer to turn on the AI kill switch.
- Steps: 1. Open the tab.
- Expected: A note that AI suggestions are paused; AI buttons disappear from the app.

### SOC-028 · Cookie settings from Settings
- User: Free
- Steps: 1. Click "Cookie settings" in this tab.
- Expected: The cookie choices open **on top of** Settings with a dimmed background; you can change and save them.
  Escape closes them and returns you to Settings.

### SOC-029 · Legal links in the tab
- User: Free
- Steps: 1. Click Privacy policy, Terms of service and Cookie notice.
- Expected: Each opens the right page.
