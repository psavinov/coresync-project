# I-14.01 · Analytics event schema (no PII)

| Field | Value |
|-------|-------|
| **ID** | I-14.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 Event schema |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `analytics/events.py` + `src/analytics/events.js`: names, typed props (ids, counts, template keys, locale, theme, role)
- [x] 2. Unknown events and free-text props fail tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: schema `backend/src/analytics/events.json` (21 server/client events; property types id/key/count/bool/enum only) + validator `analytics/events.py` (`validate_event(name, props, source)`); identical copy `frontend/coresync/src/analytics/events.json` + `events.js` (`validateClientEvent`).
- Tests: `backend/test/test_analytics_schema.py` (incl. FE copy identical, no PII-like prop names), FE `__tests__/util/analyticsEvents.test.js`. Next: I-14.02 events pipeline uses validate_event in track().

## Value

Defines exactly which product events exist and what they may contain, so analytics never collect personal data.

## Acceptance criteria

- [x] Schema shared/validated on both sides

