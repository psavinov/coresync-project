# I-08.17 · Live Today view updates

| Field | Value |
|-------|-------|
| **ID** | I-08.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-08.13, I-04.15 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.5 UI |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Today subscribes to `reminder.due` and refreshes the affected item
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- TodayView subscribes to the live stream and reloads `/actions/due-today` on a `reminder.due` notification (Vitest: `todayView.test.js` "a reminder arriving now…").
- ✅ `frontend/coresync/e2e/tests/live-today.spec.js`: with Today open, an action with `notify` due in 65 s is created through the API; it appears after the scheduler's next minute tick (reminder → notify() → SSE → due-today refetch), with no navigation. ≈ 1–2.5 min; skipped within a minute of local midnight. One full run failed only because the Mac idle-slept mid-test (scheduler frozen); run with `caffeinate -i`.

## Value

A reminder arriving at 18:00 shows up in Today without a reload.

## Acceptance criteria

- [x] Playwright: reminder due in 1 min appears without reload

