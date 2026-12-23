# I-15.08 · ICS calendar feed

| Field | Value |
|-------|-------|
| **ID** | I-15.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /api/v1/calendar/<token>.ics` with RRULEs from actions (icalendar lib)
- [x] 2. Settings: show/copy URL, regenerate, revoke
- [x] 3. Validation against sample calendars locally
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/calendar_feed/` (`ics.py` builder on icalendar 6.3.2 — 7.x needs tzdata ≥ 2025.3, we pin 2025.2; `controller.py`). `GET /api/v1/calendar/<token>.ics` (public, 404 unknown/revoked, ETag/304, 120/h per feed), `GET|POST|DELETE /users/<id>/calendar-feed`. Storage `calendar_feeds` (_id = sha256 token, token Fernet-encrypted with MFA keys), migration 0052, erased with account, export hides _id/secret. Lockfiles regenerated incl. embeddings (docker).
- Events in the user's TZID + VTIMEZONE; RRULE mapping mirrors `matches_recurrence` incl. month-end/Feb-29 clamping (BYSETPOS=-1). Tests expand every rule with dateutil and compare with `report.occurrences` (`test_calendar_feed.py`, 20).
- FE: `CalendarFeed.js` in Settings → Account (get/copy/webcal open/new link/turn off), `calendar.api.js`, `settings:calendar_feed.*` en/ru/es, `calendarFeed.test.js` (3, axe). Docs `docs/api/calendar-feed.md`.
- Open: try a real subscription from Apple/Google/Outlook once staging has a public API URL.

## Value

Actions appear in Apple, Google or Outlook calendars via a private subscription URL, with no OAuth.

## Acceptance criteria

- [x] Revoked token → 404
- [x] Recurring actions expand correctly in a calendar app (verified by expanding the RRULEs with dateutil against the app's own occurrence logic; not yet subscribed from a real Apple/Google/Outlook client — needs a public URL)

