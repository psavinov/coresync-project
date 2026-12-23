# Calendar feed (ICS) (I-15.08)

A private, read-only subscription URL with the user's actions, for Apple Calendar, Google Calendar and Outlook.
No OAuth: the random token in the URL is the credential.

| Endpoint | |
|----------|---|
| `GET /api/v1/users/<id>/calendar-feed` | `{enabled, url, created_at, last_fetched_at}` |
| `POST /api/v1/users/<id>/calendar-feed` | create, or regenerate (the previous URL answers 404 at once); 201 |
| `DELETE /api/v1/users/<id>/calendar-feed` | revoke; 204 |
| `GET /api/v1/calendar/<token>.ics` | the feed, `text/calendar`; no login. Unknown/revoked → 404. ETag/If-None-Match → 304. 120 fetches/hour per feed |

Settings → Account → *Calendar subscription*: get, copy, open via `webcal://`, make a new link, turn off.

## Contents

* Active actions (not archived); one-offs that ended more than 90 days ago are left out.
* Times are the user's local wall-clock times written with `TZID=<profile time zone>` and a VTIMEZONE (generated from
  zoneinfo by `icalendar`), so recurring events keep their local time across DST.
* An event lasts `duration_minutes` (30 min when not set). Midnight start without a duration → all-day.
* Repeating: one event with an RRULE; `end_date` gives the last day (`UNTIL`, UTC end of that local day); without
  one the series has no end. Paused days (`pauses`) are `EXDATE`s; a pause without an end ends the series. daily → `FREQ=DAILY`, weekly → `WEEKLY`, bi-weekly → `WEEKLY;INTERVAL=2` (with `weekdays`: `BYDAY`, and the event starts on the first of them), monthly → `MONTHLY`, yearly →
  `YEARLY`. Like the app (`util/date_util.matches_recurrence`), a monthly action on the 29th–31st falls on the last
  day of shorter months (`BYMONTHDAY=28,…,31;BYSETPOS=-1`) and a yearly one on Feb 29 on Feb 28. The tests expand
  every rule with dateutil and compare with the days the app counts (`report.occurrences`).
* `SUMMARY` = action, `DESCRIPTION` = "Value › Goal", `UID` = `<action id>@coresync`, `SEQUENCE` = the action's
  version (I-15.06), `TRANSP:TRANSPARENT` (doesn't block free/busy). `REFRESH-INTERVAL`/`X-PUBLISHED-TTL` 1 h
  (Google refreshes on its own schedule, typically every few hours).

## Storage and privacy

`calendar_feeds` (one per user, unique `user_id`): `_id` = sha256(token) for the lookup, the token Fernet-encrypted
in `secret` (MFA keys) so Settings can show the URL again. `last_fetched_at` is written at most every 10 min.
Erased with the account; the data export leaves out `_id` and `secret`. Responses: `Cache-Control: private`,
`X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`.
