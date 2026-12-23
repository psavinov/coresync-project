# B-113 · Chat: opening a conversation with messages doesn't show its end

| Field | Value |
|-------|-------|
| **ID** | B-113 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · Community chat (`community/Chat.js`) |
| **Found in** | /app/community/chat/:id with existing messages, mobile especially |
| **Related tasks** | I-06.22, B-077 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

Opening a chat that already has messages doesn't scroll to the latest one.

## Steps to reproduce

1. 390 × 800, a conversation with 30 messages; open it.

## Expected

The latest message and the composer are in view.

## Actual

The history box (max 60vh) was scrolled to its end, but the page around it wasn't: under the Community header, tips card and chat header, the box's bottom and the composer were below the screen (message 27 of 30 visible, last ones under the tab bar).

## Analysis / fix

- On the first `ready` render, `section.scrollIntoView({ block: 'end' })` brings the end of the chat into view; the section's `scroll-margin-bottom` (`--cs-shell-bottom` + 12 px) keeps it above the mobile tab bar.
- A `ResizeObserver` on the history's content keeps it at the bottom when content grows after that (web fonts, wrapping), unless the reader scrolled up (the existing `stickToBottom`).

Verified in Chromium with a mocked 30-message conversation at 390 px: messages 26–29 and the composer visible above the tab bar; at 1280 px unchanged.

## Acceptance criteria

- [x] Opening a chat shows the latest message and the composer.
- [x] `communityContactsChat.test.js` "[B-113] opening a chat brings its end … into view".
