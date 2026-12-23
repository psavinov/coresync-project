# I-06.16 · Chat v1 (REST + polling)

| Field | Value |
|-------|-------|
| **ID** | I-06.16 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-06.14 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.4–6.5 |
| **Owner** | — |
| **Last updated** | (done, 79504c0) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /social/conversations`, `GET …/messages?before=`, `POST …/messages`, `POST …/read`
- [x] 2. Polling 5 s open chat / 60 s badge with ETag/since cursors
- [x] 3. Plain text, links not auto-linked
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/social/chat.py` (blueprint `social_chat`): `GET /social/conversations` (open only, unread counts + `unread_total`, ETag/304), `GET …/messages?before=|after=` (ULID cursors; `after` = poll, oldest first, ETag/304; history 30/page with `next_before`), `POST …/messages {body, confirm?}`, `POST …/read`.
- Message out: `{id, mine, body, created_at, read?}` (no sender ids). Closed conversation (removed/blocked) or non-participant → 404 everywhere (history hidden; block indistinguishable from removal). Send needs `can_message` (SOCIAL_SUSPENDED → 403), `social.chat` (paid per the RBAC matrix; free users can read and mark read), 20/min, content filter: slurs/spam → 422 CONTENT_BLOCKED; contact details in the sender's first 3 messages → 422 CONTENT_WARNING unless `confirm: true`. Conversation gets `last_message_at`/`last_message_preview` (120 chars).
- Polling cadence (5 s open chat, 60 s badge) is the client's job: I-06.22 / I-06.17 should poll `after=` and `/social/conversations` with `If-None-Match`. Bodies are plain text: the UI must render them as text, never auto-link. No per-message notification (digest is I-06.17). Tests: `test_social_chat.py` (7).

## Value

Accepted contacts can message each other to keep each other accountable.

## Acceptance criteria

- [x] Removed/blocked conversations reject new messages

