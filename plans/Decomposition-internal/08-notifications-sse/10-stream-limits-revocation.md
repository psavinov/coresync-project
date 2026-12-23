# I-08.10 · Stream limits, re-auth and revocation

| Field | Value |
|-------|-------|
| **ID** | I-08.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-08.09 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.4 Auth/Limits |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `session.reauth` at token `exp`; `session.revoked` on logout / logout-all
- [x] 2. ≤ 5 streams per user (oldest closed), per-IP cap
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `events/streams.py`: `MAX_PER_USER = 5` (registering a 6th closes the oldest with reason `replaced`; the stream sends `stream.closed {reason}` before ending), `MAX_PER_IP = 50` per process (`TooManyStreams` → 429 `RATE_LIMITED`). `session.reauth` at token exp and `session.revoked` handling come from I-08.09; `revoke_current_session` (logout) now publishes `session.revoked {session_id}` too (logout-all and per-session revoke already did). Suspended users: their tokens stop validating in `authenticate` once suspension exists (plan 7).
- Tests: `test_event_streams.py`, `test_event_stream.py`.

## Value

Streams are secure: closed on logout, at token expiry and for suspended users; abuse is capped.

## Acceptance criteria

- [x] 6th stream closes the oldest

