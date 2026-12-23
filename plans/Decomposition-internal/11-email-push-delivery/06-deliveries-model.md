# I-11.06 · `deliveries` records (idempotent per channel)

| Field | Value |
|-------|-------|
| **ID** | I-11.06 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.06 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `deliveries {notification_id, channel, status, provider_id, attempts, last_error}` unique (notification_id, channel)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/deliveries.py`: `ensure` (idempotent create), `begin_attempt` (atomic pending | failed-past-backoff | sending-with-expired-lease → sending, attempts+1; else None), `mark_sent`, `mark_failed` (backoff 1, 2, 4, 8 min; dead after `MAX_ATTEMPTS` = 5), `mark_suppressed`. Channels email / push / inbox.
- Indexes `DELIVERY_INDEXES` (unique notification_id+channel, status+next_attempt_at, user_id); migration `0017_deliveries_indexes` (next: **0018**). `deliveries` added to `OWNED_COLLECTIONS`.
- Tests: `backend/test/test_deliveries.py`. The router (I-11.07) calls these.

## Value

Each notification is delivered at most once per channel, with status and errors recorded.

## Acceptance criteria

- [x] Duplicate delivery attempt is a no-op

