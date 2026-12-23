# B-112 · Chat: sent and received messages look almost the same (light and dark)

| Field | Value |
|-------|-------|
| **ID** | B-112 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · Community chat (`community/Chat.js`, new `Chat.module.css`) |
| **Found in** | /app/community/chat/:id, both themes |
| **Related tasks** | I-06.17, DS-14 |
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

In a chat, sent and received messages aren't different enough; it's easy to confuse who said what.

## Actual

Inline fills `--cs-primary-subtle` (sent) vs `--cs-surface-2` (received): #E9F1FE vs #EDF0F4 in the light theme, two dark navies in the dark one. Only the side told them apart.

## Analysis / fix

Messenger pattern, moved from inline styles to `Chat.module.css`:
- Sent: `--cs-primary` fill, `--cs-on-primary` text (5.85:1 light, 7.84:1 dark); the time / "Seen" line on-primary at 88% (5.0:1 light, 6.6:1 dark) instead of `.text-muted`.
- Received: `--cs-surface` with a `--cs-border` hairline, page text colour.
- Squared "tail" corner on the sender's side; 12 px radius otherwise.

Checked rendered with the real tokens in both themes (light and dark side by side).

## Acceptance criteria

- [x] Sent and received are distinct by fill, not just side, in both themes; all text ≥ 4.5:1.
- [x] `cssArchitecture.test.js` "[B-112] chat: …".
