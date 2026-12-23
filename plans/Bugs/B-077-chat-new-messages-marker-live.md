# B-077 · Chat: no "New messages" marker for messages that arrive while the conversation is open

| Field | Value |
|-------|-------|
| **ID** | B-077 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · `components/community/Chat.js` (`unreadMarker`) |
| **Found in** | /app/community/chat/:id (COM-021) |
| **Related tasks** | I-06.26 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Chat.js poll: when messages from the other person arrive live, the marker is set to the first of them unless one is already shown (functional setMarker). Sending clears it (existing setMarker(null)); reopening recomputes from the unread count. Tests: communityContactsChat [B-077]; testplan COM-017/018/020..023 passes ('New messages' on the receiving side).


## Description

With the chat open, a message from the other person appears live (SSE ping → fetch) and is announced, but no "New messages" marker is drawn above it. `unreadMarker(messages, unread)` uses the unread count, and live messages are marked read at once, so the count is 0.

## Steps to reproduce

1. Advanced and Premium are contacts; Premium opens the chat.
2. Advanced sends "Hi!".
3. Watch Premium's screen.

## Expected

The message appears without reloading, below a "New messages" marker; screen readers hear it (COM-021).

## Actual

Message appears live (good) and is announced; no marker.

## Analysis

Remember the id of the first message that arrived live after opening (or the unread count before marking read) and place the marker there until the user sends or leaves.

## Acceptance criteria

- [x] Live messages from the other person get the marker
- [x] Marker clears after the user replies or reopens
