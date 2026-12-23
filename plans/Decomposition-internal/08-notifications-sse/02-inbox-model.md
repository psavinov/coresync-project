# I-08.02 · Notification inbox model

| Field | Value |
|-------|-------|
| **ID** | I-08.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-08.01 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `notifications` per §8.3.1 with ULID ids, unique partial `(user_id, dedupe_key)`, TTL 90 days
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/notifications/`: `model.InboxNotification` (ULID `_id` from `util/ulid.py`, `type` enum per §8.3.1, `i18n {code UPPER_SNAKE, params}`, priority, `read_at`, `delivered`, optional `dedupe_key`), `repository` (`insert` → None on a duplicate key, `page(before, limit ≤ 100, unread)`, `unread_count`, `mark_read`, `mark_all_read`, `mark_delivered`).
- Indexes `INBOX_INDEXES` on `notifications`: (user_id, _id desc), unique partial (user_id, dedupe_key), TTL 90 days on created_at; migration `0021` first moves leftover skip docs to `reminder_skips` and drops old skip indexes (next **0022**). `reminder_skips.READ_LEGACY` is now False (window closed).
- Tests: `backend/test/test_inbox.py`.

## Value

Every notification is stored once with an id, type, i18n code and dedupe key, ready to deliver to any channel.

## Acceptance criteria

- [x] Duplicate dedupe key ignored

