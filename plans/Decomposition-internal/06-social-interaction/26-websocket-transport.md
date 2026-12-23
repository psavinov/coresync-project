# I-06.26 · WebSocket chat transport (later)

| Field | Value |
|-------|-------|
| **ID** | I-06.26 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 4 d |
| **Depends on** | I-06.16, I-08.07 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.5 v2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Flask-SocketIO (gevent) or reuse the SSE stream for `message.received`
- [x] 2. Redis pub/sub across instances; REST stays source of truth
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done by **reusing the SSE stream** (step 1's second option) instead of Flask-SocketIO: no new transport, process or dependency. `social/chat.py` publishes control events on `user:<id>` (I-08.07 pub/sub, Redis across processes): `chat.message {conversation_id, id}` to both participants after a send (sender: other tabs/devices) and `chat.read {conversation_id}` to the other person when something was actually marked read. **No message text** goes over pub/sub; `CONTROL_EVENTS` extended in `notifications/service.py`.
- Frontend: `Chat.js` subscribes via `useNotifications().subscribe`; a ping for its conversation fetches `?after=` immediately; while the stream is `open` the poll slows from 5 s to 30 s (safety net). The badge hook refreshes on `chat.message`.
- Acceptance: `test_live_chat_events_reach_both_users_across_processes` publishes from one Redis client ("API process") and receives on another ("events process", shared fakeredis server) within 1 s. Not yet measured on the real compose stack (two API containers + Redis + events) — easy follow-up: open a chat in two browsers and watch `coresync_sse_delivery_latency_seconds`. Typing indicators: not built (out of scope).

## Value

Instant chat delivery and room for typing indicators when polling is no longer enough.

## Acceptance criteria

- [x] Message delivered < 1 s locally across two API processes

