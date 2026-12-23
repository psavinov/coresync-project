# B-076 · Community chat on Free shows the composer; "Chat: available on Advanced." appears only after trying to send

| Field | Value |
|-------|-------|
| **ID** | B-076 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · `components/community/Chat.js` |
| **Found in** | /app/community/chat/:id as Free (COM-025) |
| **Related tasks** |  |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Chat.js reads `useEntitlement('social.chat')`; when false the composer is replaced by `<UpgradePrompt feature="social.chat">` ('Chat: available on Advanced.'), history stays readable. Unknown entitlements keep the composer (the server still enforces). Tests: communityContactsChat [B-076]; testplan COM-025 passes.


## Description

A Free user with a contact opens the conversation and gets a normal textbox and Send button. Typing and pressing Enter sends nothing; only then the upgrade note "Chat: available on Advanced. See what each plan includes" shows.

## Steps to reproduce

1. Free user accepts an invite from an Advanced user.
2. Contacts › open the contact.
3. Type a message › Enter.

## Expected

No composer; "Chat: available on Advanced." with a plans link shown up front (COM-025).

## Actual

Composer and Send shown; message not sent; the note appears after the attempt.

## Analysis

Check the `social.chat` entitlement before rendering the composer (the same source the upgrade note uses) and render the note in its place.

## Acceptance criteria

- [x] Free: no textbox/Send, note visible on open
- [x] Advanced: unchanged
