# 15 · Community

`/app/community` — "People like you" (Discover), Invites, Contacts and Chat. Use two accounts in two browsers (e.g.
Premium B in Chrome, Premium in Firefox).

**Before you start (once):** for Free, Premium B and Premium: complete the community setup (SOC-002), give all three
the same chat language (English) and overlapping values (e.g. Health, Family, Growth). New suggestions are computed in
the background — allow ~10 minutes after changing your card, or ask the developer to run the matching job.

### COM-001 · Community needs the setup
- User: an account in the community setup not done (e.g. a new account older than 7 days, or Admin)
- Steps: 1. Click "Community".
- Expected: "Community isn't available for your account yet:" with the reasons and "Open Social & privacy".

### COM-002 · Safety tips on first visit
- User: Premium B (first visit to Community)
- Steps: 1. Open Community.
- Expected: "Stay safe in the community" with "Read the safety guide" (opens the Help article) and "Got it". It doesn't
  come back after "Got it".

### COM-003 · People like you
- User: Premium B
- Steps: 1. Community › Discover.
- Expected: "People like you" cards with an alias (no names or photos), a similarity badge (Very similar / Similar /
  Some overlap), "Why you match" (shared values, goal areas, what you're both looking for) and languages. Free and
  Premium (set up as above) are among them.

### COM-004 · Show more and the daily page limit
- User: Free
- Steps: 1. Click "Show more" until it stops.
- Expected: After 3 pages: "You've seen all the suggestion pages for today." (Premium: 10 pages).

### COM-005 · Not interested
- User: Premium B
- Steps: 1. On a card click "Not interested".
- Expected: "<alias> won't be suggested for 30 days." The card disappears.

### COM-006 · Send an invite
- User: Premium B
- Steps: 1. On Premium's card click "Invite". 2. Pick a message ("Want to keep each other accountable on our goals?").
  3. Add a note. 4. "Send invite".
- Expected: "Invite <alias>" dialog with "Pick a message" and "Add a personal note (optional)" ("<n> of <max>
  characters"). "Invite sent to <alias>."

### COM-007 · Note too long
- User: Premium B
- Steps: 1. Type a note over the limit.
- Expected: "Keep the note to <max> characters."; sending is blocked.

### COM-008 · Note with contact details is refused
- User: Premium B
- Steps: 1. Note: "call me +34 600 000 000" › Send.
- Expected: Refused with a message that invites can't contain contact details or offensive words.

### COM-009 · Only one open invite per pair
- User: Premium B (invite to Premium pending)
- Steps: 1. Try to invite Premium again.
- Expected: "There's already an invite between you."

### COM-010 · Weekly invite limit (Free)
- User: Free
- Steps: 1. Send 1 invite. 2. Try a second within the same week.
- Expected: The second is refused with "Invites per week: you've used all 1 for now. More from <date>." and a plans
  link.

### COM-011 · Invite received
- User: Premium (after COM-006)
- Steps: 1. Look at the Community badge and the bell. 2. Community › Invites › Received.
- Expected: "1 new invite" badge; inbox "Someone from the community sent you an invite". The invite shows the alias,
  message and note, with Accept, Decline, Block.

### COM-012 · Accept an invite
- User: Premium
- Steps: 1. "Accept".
- Expected: "You're now contacts with <name> (@<handle>)." Real name and handle are shown only now. Premium B sees
  "Accepted: <name> (@<handle>)" under Sent.

### COM-013 · Decline an invite
- User: Free (has an invite from Premium B)
- Steps: 1. "Decline".
- Expected: "Invite from <alias> declined. They won't be told." Premium B's Sent list keeps showing "No response yet"
  until it expires.

### COM-014 · Withdraw a sent invite
- User: Premium B (pending invite)
- Steps: 1. Invites › Sent › "Withdraw".
- Expected: "Invite to <alias> withdrawn." It disappears from the receiver's list.

### COM-015 · Sent invites list
- User: Premium B
- Steps: 1. Invites › Sent.
- Expected: Invites from the last 30 days with status: No response yet / Expired / Accepted. Empty: "You haven't sent
  any invites in the last 30 days."

### COM-016 · Block from an invite
- User: Free (has an invite)
- Steps: 1. "Block" › confirm "Block <alias>?".
- Expected: "<alias> is blocked." Neither of you sees the other in suggestions again; they can't invite you.

### COM-017 · Contacts
- User: Premium B (contact with Premium)
- Steps: 1. Community › Contacts.
- Expected: Premium's name and handle, "No messages yet: say hello." (or the last message) and an unread count.

### COM-018 · Remove a contact
- User: Premium B
- Steps: 1. "More actions for <name>" › "Remove contact" › confirm.
- Expected: "<name> was removed from your contacts." The chat is no longer available to either.

### COM-019 · Contacts limit (Free)
- User: Free with 3 contacts
- Steps: 1. Accept a 4th invite.
- Expected: Refused with "Contacts: up to 3 on your plan."

### COM-020 · Chat: send a message
- User: Premium B (contact with Premium)
- Steps: 1. Contacts › open Premium. 2. Type "Hi!" › Enter.
- Expected: "Conversation with <name>"; the composer says "Enter to send, Shift+Enter for a new line." The message
  appears as "You: Hi!" with "Sent", then "Seen" once Premium opens it.

### COM-021 · Chat: receive live
- User: Premium with the chat open; Premium B sends a message
- Steps: 1. Watch Premium's screen.
- Expected: The message appears without reloading, below a "New messages" marker; screen readers hear "New message
  from <name>: …". If the chat isn't open, the inbox shows "<name> sent you a message".

### COM-022 · Chat: contact details warning
- User: Premium B, in one of the first messages
- Steps: 1. Send "my email is a@b.co".
- Expected: "Share contact details?" with "Send anyway". Nothing is sent until you confirm.

### COM-023 · Chat: message too long
- User: Premium B
- Steps: 1. Paste a very long message.
- Expected: "Keep the message to <max> characters."

### COM-024 · Chat: older messages
- User: Premium B (long conversation)
- Steps: 1. Scroll up › "Show earlier messages".
- Expected: Older messages load above, keeping your place.

### COM-025 · Chat on Free
- User: Free (has a contact)
- Steps: 1. Open the contact. 2. Send "Hi!".
- Expected: The composer is there; the message appears as "You: Hi!". No "Chat: available on Premium." note.

### COM-026 · Report a person
- User: Premium B
- Steps: 1. On a card, invite or chat: "Report". 2. Pick "Spam or advertising", add a note, tick "Also block
  <name>". 3. "Send report".
- Expected: "Choose a reason." if none picked. After sending: "Thanks: our moderators will review your report." The
  person is blocked.

### COM-027 · Three reports suspend a person
- Users: Free, Premium B and Premium each report a fourth (new) account
- Steps: 1. Send the three reports.
- Expected: The reported account's community features are suspended: it sees "Community features are suspended for
  your account." and disappears from suggestions.

### COM-028 · Opting out removes you from lists
- User: Premium
- Steps: 1. Turn off "Show me in “People like you”". 2. Check Premium B's Discover.
- Expected: Premium no longer appears for anyone.

### COM-029 · Community badge
- User: Premium with a new invite and an unread message
- Steps: 1. Look at the navigation.
- Expected: "2 new in Community"; the sections show "1 new invite" and "1 unread message". The badges clear once seen.

### COM-030 · Community switched off (beta wave 1, BR-17)
- User: Free, with the `social` flag off (the seeded state)
- Steps: 1. Look at the navigation. 2. Open `/app/community`. 3. Settings › Social & privacy. 4. Call
  `GET /api/v1/social/contacts` with the user's token.
- Expected: 1. No "Community" item. 2. Back on `/app`. 3. No "Community visibility" or matching settings; the general
  privacy and AI settings are there. 4. 404 with code `SOCIAL_OFF`. Blocking and reporting still work. Turning the
  flag on (Admin flags API) brings everything back without a deploy.

### COM-031 · A new database starts with Community off (I-06.27)
- User: Admin, on a stack with a fresh database
- Steps: 1. `GET /api/v1/admin/flags`. 2. Log in as any user.
- Expected: `social` is `enabled: false`, rollout 0, cohort `beta`. Nobody sees Community, not even users in the `beta`
  cohort. It is turned on only when the criteria in `docs/beta.md` ("When Community comes back") are met.
