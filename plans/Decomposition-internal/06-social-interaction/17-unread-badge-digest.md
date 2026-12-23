# I-06.17 · Unread badge and digest hook

| Field | Value |
|-------|-------|
| **ID** | I-06.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-06.16 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Header badge for pending invites + unread messages
- [x] 2. Emit `invite.received`/`message.received` via notify() when I-08 exists
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Backend: `GET /social/badge` in `social/chat.py` → `{invites, messages, total}` (pending received invites not expired + unread messages in open conversations; ETag/304; token only). Chose one cheap endpoint over polling `/social/conversations` + invites separately.
- `message.received` inbox notice (`MESSAGE_RECEIVED`, params `{name}` = the contact's display name/handle, data `{conversation_id}`) once per **unread batch**: only when the recipient had nothing unread from the sender in that conversation (then push/e-mail digest say it once until read). `invite.received` / `invite.accepted` already existed (I-06.11/12). Digest lines for INVITE_RECEIVED / INVITE_ACCEPTED / MESSAGE_RECEIVED added in `notifications/digests.py` (en/ru/es).
- Frontend: `context/useSocialBadge.js` = one shared poller for the page (60 s, `If-None-Match`, paused while hidden, immediate on tab return / `invite.*`/`message.received` notifications / `chat.message` pings / `refreshSocialBadge()` after reading a chat or answering an invite); only with the `social` flag on. `components/community/CountBadge.js` (number hidden from SR, label read instead) on the header Community link, the mobile tab bar and the Invites/Contacts sub-nav. `client.request(..., { etag })` → `{notModified, etag, data}` (no-store fetch). Inbox links: invites → Invites/Contacts, message → its chat.
- Tests: `test_social_chat.py` (badge + notify-once), `communityContactsChat.test.js` (badge), `conditionalRequest.test.js`. ru/es texts approved by the owner.

## Value

Users notice new invites and messages from anywhere in the app.

## Acceptance criteria

- [x] Badge updates within the polling interval

