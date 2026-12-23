# I-15.12 · Offline check-in queue (PWA)

| Field | Value |
|-------|-------|
| **ID** | I-15.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.24, I-15.05 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.2 Offline |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Queue check-ins in IndexedDB when offline; replay with idempotency keys
- [x] 2. Pending indicator in Today
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/util/offlineQueue.js` (IndexedDB `coresync-offline`/`check-ins`, memory fallback; one entry per occurrence with its own Idempotency-Key; `flushCheckIns` oldest first, stops on network errors, drops final 4xx, keeps 401/408/429/5xx; one flush at a time; `useCheckInQueue` flushes on mount/online/token). TodayView: offline (or offline start) queues instead of being read-only; a check-in failing with a network error is queued; queued ones count as done, "N check-ins saved on this device"/"Syncing…" indicator, Undo, synced toast. Logout clears the queue. `checkInAPICall(..., { idempotencyKey })`.
- Tests: `__tests__/util/offlineQueue.test.js` (5, fake-indexeddb devDep: no duplicates after reconnect with a lost answer, concurrent flushes, key rotation on status change, 4xx/401/5xx) + 2 Today tests (old "read-only offline" test replaced). Strings en/ru/es; offline banner updated. Docs `docs/pwa-offline-check-ins.md`.
- Not yet tried in a real browser with DevTools "Offline" (unit/component tests only).

## Value

Users can check off actions on the subway; they sync when the connection returns.

## Acceptance criteria

- [x] No duplicates after reconnect (test)

