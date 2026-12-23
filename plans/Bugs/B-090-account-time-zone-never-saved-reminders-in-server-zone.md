# B-090 · Account time zone is never saved: reminders and scheduled emails use the server's zone

| Field | Value |
|-------|-------|
| **ID** | B-090 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · API client / Backend · reminders, digests |
| **Found in** | testplans 22 TZ-002, TZ-003 (spec `22-24.spec.mjs`) |
| **Related tasks** | BE-18, I-08.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced by TZ-002/TZ-003; filed per the test-run rule.

## Description

A user outside the server's default zone (Europe/Madrid) gets "Notify me" reminders at the wrong hour: an action
at 10:00 in New York is scheduled for 10:00 Madrid time (04:00 in New York).

## Steps to reproduce

1. Browser in America/New_York; log in; add an action tomorrow 10:00 with "Notify me".
2. Read `reminder_schedule` for it (or wait for the email).

## Expected

`tz: America/New_York`, fire time 15:00 UTC (winter). The account's `timezone` is America/New_York.

## Actual

`tz: Europe/Madrid`, fire time 09:00 UTC. `users.timezone` is never set.

## Analysis

Request handlers use `resolve_timezone()` (the `X-Timezone` header first), but reminders
(`util/reminder_schedule.user_timezone`, used by `action_controller` and `goal_controller`) and background jobs
(`derived_signals`, social matching) only read the profile's `timezone`, which nothing writes: the SPA sends the
header (`util/api/client.js`) but never PATCHes `timezone`, and the backend doesn't store the header. Fix idea:
store the header zone on the user when it differs (login, or any authenticated request, rate-limited), which
already triggers `reminder_schedule.resync_user`; or use the header zone in `sync_action` too.

## Fix

`util/user_timezone.remember_timezone`, called from `token_required`: a valid `X-Timezone` that differs from the account's zone is saved and `reminder_schedule.resync_user` moves the reminders. Regression test `test_account_follows_the_browser_time_zone`; TZ-002/TZ-003 pass.

- Fixed on request.

## Acceptance criteria

- [x] TZ-002: the account's time zone follows the browser (and changes after travel).
- [x] TZ-003: the reminder row has the user's zone and the right UTC fire time.
- [x] Existing reminders move when the zone changes.
