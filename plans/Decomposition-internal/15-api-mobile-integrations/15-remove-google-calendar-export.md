# I-15.15 · Remove the client-side Google Calendar export

| Field | Value |
|-------|-------|
| **ID** | I-15.15 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-15.13 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. SPA: remove the switch, calendar picker, token request and `util/googleCalendar.js`
- [x] 2. API: `actions.google` ignored on create and update, dropped from the answers; entitlement `actions.google_calendar` retired (migration re-seeds)
- [x] 3. Help, privacy text, test plans and docs point at the calendar feed
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. Migration 0069 strips the feature from every role and `google` from actions; old clients that send it are ignored. CSP no longer allows www.googleapis.com. ACT-015 rewritten, ACT-016 retired. E-15.04 is thereby obsolete.

## Value

The export only creates events: later edits, deletes and check-ins never reach Google. The calendar feed (ICS) stays in step and covers the need, so the export, its OAuth scope and its entitlement go.

## Acceptance criteria

- [x] No calendar scope is requested anywhere
- [x] Old clients that still send `google` get no error
