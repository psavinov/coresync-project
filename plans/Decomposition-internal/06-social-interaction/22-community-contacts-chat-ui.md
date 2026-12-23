# I-06.22 · Community UI: Contacts and Chat

| Field | Value |
|-------|-------|
| **ID** | I-06.22 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-06.16, I-06.20 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Contacts list (avatar, last message, ⋯ Remove/Block/Report)
- [x] 2. Thread view, composer, unread markers, start-of-conversation safety note, live region for new messages
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Routes `/app/community/contacts` and `/app/community/chat/:conversationId` (App.js, `routeTitles`), sub-nav in `Community.js` (`sectionFor`; a chat highlights Contacts without aria-current).
- `Contacts.js`: avatar, name + @handle (name links to the chat), last message preview (plain text) + relative time, unread pill, ⋯ menu `ContactActions.js` (Remove with confirm → `DELETE /social/contacts/<id>`; Block → `POST /social/blocks {user_ref}`; Report → `ReportDialog`: reason radios (required), optional note ≤ 1000, "Also block" **on by default** (choice), `POST /social/reports` context `contact`). Changes in place + polite live region.
- `Chat.js`: newest page first, "Show earlier messages" (`next_before`), `<ChatStartNote />` once the start is reached; `<ol>` of messages with SR prefixes ("You:" / "Ana:"), bodies `white-space: pre-wrap`, never linked; "Seen/Sent" on mine (poll cursor starts before my oldest unseen message so read state refreshes); "New messages" marker before the unread ones; marks read on open and on new messages. Poll every 5 s with ETag (paused while hidden). Composer: Enter sends, Shift+Enter new line (IME-safe); CONTENT_WARNING → confirm → resend `confirm: true`; CONTENT_BLOCKED (words/spam) inline; FEATURE_NOT_AVAILABLE → UpgradePrompt; SOCIAL_SUSPENDED message; 404 → "no longer available" + back link. Scroll follows new messages only when already at the bottom; the history region is keyboard-focusable.
- Texts `community.contacts.*`, `community.chat.*`, `community.report.*`, `community.badge.*` (en/ru/es, ru/es approved by the owner). Key-parity test in `communityDiscover.test.js` now ignores plural suffixes. Tests: `communityContactsChat.test.js` (13, incl. axe on list and thread). Not checked by eye in a browser yet.

## Value

A simple, accessible chat with contacts, including safety controls.

## Acceptance criteria

- [x] New messages announced politely to screen readers

