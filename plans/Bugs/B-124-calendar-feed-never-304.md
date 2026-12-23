# B-124 · Calendar feed: "not modified" (304) never works after the first second

| Field | Value |
|-------|-------|
| **ID** | B-124 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend (`calendar_feed/ics.py`) |
| **Found in** | API contract recording (`test_subscribe_fetch_regenerate_revoke` failed when two requests fell in different seconds) |
| **Related tasks** | I-15.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The ETag was a hash of the whole ICS body, which has `DTSTAMP` = the time of the answer. Every poll by a calendar app got a new ETag and the full feed instead of 304.

## Fix

`etag_for` leaves the `DTSTAMP` lines out. Test: `test_the_etag_changes_with_the_calendar_not_with_the_clock`.
