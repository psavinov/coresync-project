# 8. Notifications plan: real-time delivery over Server-Sent Events (SSE)

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

## 8.1 Current state

| Piece | Today |
|-------|-------|
| "Notifications" | **Computed on demand.** `GET /users/{id}/notifications` returns the actions due *today* (user timezone) minus skipped ones. Nothing is stored or pushed. |
| Skips | The `notifications` collection actually stores **reminder skips** (`mode` 1 = skip today, 2 = stop), with a TTL on `expire_at`. The name is misleading. |
| FE | `Header` fetches on login, on tab focus and when the day changes (a 60 s interval check). There's no live update; a reminder due at 18:00 never "arrives". |
| `notify` flag on actions | Stored, never used (no scheduler, no email/push). |
| Future producers | Social invites and messages (plan 6), report ready / weekly review (plan 2), insights, system notices (plan 7 role changes, security alerts). |

**Goal:** every notification is created once, stored in an inbox, and delivered **immediately** to every open tab of the user over **SSE**, with no polling. Missed events are replayed after reconnects. When no tab is open, the same event can fall back to Web Push or email (plans 4 and 0), without changing producers.

## 8.2 Why SSE (and not WebSocket or polling)

- Traffic is **server → client only** (client actions such as "mark read" are normal REST calls). SSE is exactly that, over plain HTTP.
- Built-in **reconnect and `Last-Event-ID` replay**; works through standard proxies and CDNs with HTTP/2; simpler auth and load balancing than WebSockets.
- Chat (plan 6) can use the same stream for "new message" events. A WebSocket is only needed later for typing indicators or presence.

## 8.3 Architecture

```
 Producers                         Store + fan-out                        Delivery
 ───────────                       ───────────────                        ────────
 API handlers (invite sent,   ─┐
 message posted, role change)  │    notifications (Mongo, inbox)          SSE gateway (/events/stream)
 Reminder scheduler (worker) ──┼──► 1. insert doc (ULID id)        ──►    · subscribed to Redis channel user:<id>
 Report job (weekly snapshot) ─┘    2. PUBLISH user:<id> {event}           · writes "id/event/data" frames to each open stream
                                    (Redis pub/sub)                        · heartbeats, replay from Mongo on reconnect
                                                                           Offline fallback (later): Web Push / email digest
```

### 8.3.1 Notification model (new inbox)

```text
notifications {
  _id: ULID (string, time-sortable → used as SSE event id),
  user_id, type: "reminder.due" | "invite.received" | "invite.accepted" | "message.received"
               | "report.ready" | "insight.new" | "system.notice" | "security.alert",
  data: { action_id?, goal_id?, value_id?, invite_ref?, conversation_id?, report_id?, … },   # ids + params only
  i18n: { code: "REMINDER_DUE", params: { summary: "Call mom" } },    # FE renders text (plan 1)
  priority: "low" | "normal" | "high",
  created_at, read_at?, delivered: { sse_at?, push_at?, email_at? },
  dedupe_key?                                       # e.g. "reminder:<action_id>:<date>" (unique per user)
}
idx (user_id, _id desc); unique partial (user_id, dedupe_key); TTL 90 days (created_at)
```

**Migration of names:** rename today's skip collection `notifications` to **`reminder_skips`** (same fields and TTL) *before* introducing the inbox. Use a one-off migration script plus a code change in one release, with a compatibility read from the old name for one day.

### 8.3.2 Reminder scheduler (makes `notify` real)

- New `reminder_schedule` collection: `{action_id, user_id, next_fire_at (UTC), local_time, tz}`, indexed on `next_fire_at`.
  - It's maintained by action create/update/delete and by user timezone changes.
  - `next_fire_at` comes from the action's local `start_date` time-of-day and recurrence (`date_util.matches_recurrence`), converted to UTC with the user's timezone (DST-safe via `zoneinfo`).
- **Worker loop** (every 30–60 s, in the worker container from plan 0):
  1. `find_one_and_update` due rows (`next_fire_at <= now`) with a lease, so it's safe with several workers.
  2. If not skipped (`reminder_skips`) and `notify=true`, create a `reminder.due` notification with `dedupe_key=reminder:<action>:<local date>` (idempotent).
  3. Compute the next occurrence.
- Morning summary option (later): one "Today you have 4 actions" notification at a preferred hour, instead of one per action.

### 8.3.3 Publish

`notifications/service.py → notify(user_id, type, data, i18n, dedupe_key=None)`:
1. inserts (ignoring duplicate `dedupe_key`), then
2. `PUBLISH user:<id> <json frame>` to Redis, and also `PUBLISH` control events (`notification.read`, `session.revoked`).

Producers call only this function; they never know about SSE.

### 8.3.4 SSE gateway

- **Endpoint:** `GET /events/stream` with `Accept: text/event-stream`.
- **Response headers:** `Content-Type: text/event-stream`, `Cache-Control: no-cache`, `X-Accel-Buffering: no`, `Connection: keep-alive`. CORS with credentials uses the same allow-list.
- **Frames:**
  ```
  id: 01JDQ3K8Z8M0W4…            ← ULID of the notification
  event: notification.created
  data: {"id":"01JDQ…","type":"reminder.due","i18n":{"code":"REMINDER_DUE","params":{"summary":"Call mom"}},"data":{"action_id":"a1"},"created_at":"…"}

  : keep-alive                    ← comment heartbeat every 20 s (under Cloudflare's 100 s and the ALB idle timeout)
  ```
  Other event types: `notification.read` (sync between tabs/devices), `unread.count`, `session.reauth`, `session.revoked`.
- **Replay:** on connect, if the `Last-Event-ID` header (or `?last_event_id=` for the first connect) is present, send stored notifications with `_id > last_id` (cap 100), then switch to live Redis messages. Without it, send an `unread.count` snapshot.
- **Auth:**
  - The **access token is sent in the `Authorization` header** using a fetch-based SSE client (the native `EventSource` can't set headers, and tokens must not go in URLs or logs).
  - On connect the server validates the token and its session (`sid`, plan 03). It closes the stream at the token's `exp` with an `event: session.reauth`; the client refreshes through the cookie and reconnects with `Last-Event-ID`, so nothing is lost.
  - On logout or `logout-all`, a `session.revoked` control message on the user channel closes all of that session's streams immediately.
  - *Alternative* if the native `EventSource` is preferred: `POST /events/ticket` returns a 60-second single-use ticket for `?ticket=`.
- **Limits:** ≤ 5 concurrent streams per user (oldest closed), per-IP connection cap, and one Redis subscription per stream (or one shared subscriber per process routing to local queues; see below).

### 8.3.5 Running long-lived connections with Flask

Current API workers (`gthread`) would be exhausted by open streams. Options:

| Option | How | Pros / cons |
|--------|-----|-------------|
| **A. Same codebase, dedicated gevent process group (recommended)** | Deploy the same image twice. The API runs `gunicorn -k gthread`. The events service runs `gunicorn -k gevent --worker-connections 2000 events_app:app`, with only the `/events/*` blueprint and an async Redis subscriber. The load balancer routes `/events/*` to it. | Reuses auth, config and models; isolates load; one language. A gevent monkey-patch applies only in that process. |
| B. Separate async service (Starlette/FastAPI or Node) | Shares `SECRET_KEY`, Mongo and Redis | Best scalability; second stack to maintain |
| C. Same API workers | — | Not viable beyond a handful of users |

Inside the events process, a **single Redis `PSUBSCRIBE user:*` connection per process** dispatches messages to in-memory per-user queues (`gevent.queue`). That's O(1) Redis connections per process, not per client.

**Dev mode:** if `REDIS_URL` isn't set, use an in-process pub/sub (single process) so `python main.py` still works locally; the gateway falls back to the threaded server.

### 8.3.6 Infrastructure notes
- **Redis** is required (already planned in plan 0, option B): ~$10–15/mo.
- Load balancer and proxies: idle timeout ≥ 60 s, response buffering off for `/events/*`, and **HTTP/2** at the edge. With HTTP/1.1 browsers allow only 6 connections per host, which multiple tabs would exhaust.
- Capacity: a gevent worker handles thousands of idle streams; memory is ~20–50 KB per connection. 10k concurrent users ≈ 2 small containers.

## 8.4 API changes

| Endpoint | Description |
|----------|-------------|
| `GET /events/stream` | SSE stream (above) |
| `POST /events/ticket` | Optional, for the native EventSource alternative |
| `GET /users/{id}/inbox?before=&limit=&unread=` | Notification history (paged) |
| `GET /users/{id}/inbox/unread-count` | Badge initial value / fallback |
| `POST /users/{id}/inbox/{nid}/read` · `POST /users/{id}/inbox/read-all` | Mark read; publishes `notification.read` so other tabs/devices update |
| `GET/PATCH /users/{id}/notification-preferences` | Per type: `in_app`, `push`, `email` (`off/instant/daily/weekly`), quiet hours, morning summary time |
| `GET /users/{id}/actions/due-today` | Today's due actions (renamed from today's `GET /users/{id}/notifications`; the old path stays as a deprecated alias for one release) |

RBAC (plan 7): optional features such as `notifications.email_digest` and `notifications.push`, if tiers should differ.

## 8.5 Frontend

- **`NotificationsProvider`** (React context), mounted when logged in:
  - **Connection manager** using `@microsoft/fetch-event-source`: sends `Authorization: Bearer <in-memory token>` and `Last-Event-ID`; exponential backoff with jitter (1 s → 30 s); on `session.reauth` it refreshes the token through AuthContext and reconnects; on `session.revoked` it logs out.
  - **One stream per browser, not per tab:** tabs elect a **leader** via `BroadcastChannel` (or the Web Locks API `navigator.locks.request('coresync-sse')`). The leader holds the SSE connection and rebroadcasts events to the other tabs. If the leader closes, another tab takes over.
  - **Visibility:** keep the stream while any tab is visible. After 10 minutes with every tab hidden, close it (save resources) and rely on Web Push or email later; reconnect with replay when a tab becomes visible.
  - **Fallback:** after 3 failed connection attempts, or if the browser lacks streaming fetch, poll `unread-count` every 60 s until SSE recovers.
- **UI:**
  - Bell badge = live unread count.
  - Dropdown/inbox list with relative times, grouped "Today / Earlier"; *Mark all read*; each item deep-links (action → goal page, invite → Community, report → report page).
  - **Toasts** for `high` priority (reminder due, invite received), with an `aria-live="polite"` region (plan 4 a11y).
  - The **Today view** updates live when a reminder arrives.
  - Texts come from `i18n.code` + `params` (plan 1), so no server-rendered strings.
- The old polling in `Header` (focus/day-change refetch) is removed once SSE is live, except for the fallback path.

## 8.6 Security & privacy
- Tokens are never in URLs. Streams are bound to the authenticated session and closed on revocation and on token expiry.
- A user can only ever subscribe to their own channel (`user:<token.sub>`). The channel name is derived on the server, never from client input.
- Payloads carry ids and parameters only. Message bodies (plan 6) are **not** pushed in full: a preview only, and only if the user allows previews.
- Rate-limit connection attempts, and close streams of suspended or deleted users.
- Notification documents are included in the GDPR export and deleted with the account.

## 8.7 Testing
- **Unit:** frame serialisation, heartbeat timing, replay after `Last-Event-ID`, dedupe keys, `next_fire_at` computation across DST changes and timezones, skip handling.
- **Integration (fakeredis + gevent test server):** producer → stream receives within 1 s; two streams for one user both receive; another user's stream receives nothing; reconnect replays missed events; `session.revoked` closes the stream; token expiry triggers `session.reauth`; 6th stream closes the oldest.
- **FE (Vitest):** connection manager with a mocked stream; leader election across two simulated tabs (BroadcastChannel mock); backoff and fallback polling; badge and toast updates; accessible live region.
- **E2E (Playwright):** create a reminder due in 1 minute and assert the toast appears without a reload; open two tabs and mark read in one → the other updates.
- **Load test** (k6 / Locust SSE): 10k concurrent streams on 2 events containers, p95 delivery latency < 1 s.

## 8.8 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Rename skips collection → `reminder_skips`; inbox model + `notify()` service + inbox REST API + preferences | 3 d |
| 2 | Redis pub/sub layer (+ in-process dev fallback); events process (gevent) with `/events/stream`, auth, heartbeats, replay, limits, revocation | 4 d |
| 3 | Reminder scheduler (`reminder_schedule`, worker lease loop, DST-safe next fire) | 3 d |
| 4 | FE NotificationsProvider (fetch-event-source, leader election, backoff/fallback), bell/inbox/toasts, live Today view | 4 d |
| 5 | Producers: social (plan 6), report ready (plan 2), role/security notices (plans 7/03) | 1 d each as they land |
| 6 | Infra: Redis, LB routing `/events/*`, idle timeouts, HTTP/2; observability (open streams, delivery latency) | 2 d |
| 7 | (Later) offline fallback: Web Push via service worker (plan 4 PWA) + email digests | 4 d |
| **Total (phases 1–4, 6)** | | **≈ 16 dev-days** |

**Acceptance criteria:**
- A reminder or invite appears in an open tab within **≤ 2 s** of creation, with no polling requests in the network log.
- After a network drop, missed notifications appear on reconnect, without duplicates.
- Logging out closes streams in all tabs immediately.
- Unread counts stay consistent across tabs and devices.
