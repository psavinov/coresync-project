# B-008 · Setting the date of birth doesn't fill in the age range

| Field | Value |
|-------|-------|
| **ID** | B-008 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Backend · users; Frontend · settings |
| **Found in** | Sign-up, Settings → Profile (`POST /users`, `PATCH /users/<id>`) |
| **Related tasks** | I-13.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (fab59bb). Backend: `util.age.age_range_for(dob, today)`; `create_user` sets it from the required DOB (overriding a contradicting client value); `update_user` sets it when a DOB is sent; `user_json_with_flags` derives it on every read when a DOB is on file, so it moves with birthdays; migration `0027_age_range_from_dob` back-fills existing users (users without a DOB keep their choice; `down` is a no-op). Frontend: `ageRangeFor` in `util/dates.js` mirrors the backend; Settings fills the range when the DOB changes, and the select is disabled with "Set from your date of birth." (en/ru/es) while a DOB is set. Tests: `backend/test/test_age_range.py` (17), `ageRange.test.js`; `layout.test.js` "saves edits" now uses a profile without a DOB.

## Description

The user record has both `date_of_birth` and `age_range` (0-17, 18-24, … 65+). Entering a date of birth at sign-up or changing it in Settings leaves the age range empty (or stale), although it follows directly from the date.

## Steps to reproduce

1. Sign up with a date of birth (required since I-13.11), or open Settings → Profile and change the date of birth.
2. Save, then look at "Age range" in Settings.

## Expected

The age range matches the date of birth right away, in the form and in the stored record, and stays correct as the user gets older.

## Actual

The age range stays empty (or keeps its old value) until the user picks it by hand; it can contradict the date of birth.

## Analysis

`create_user` and `update_user` store whatever `age_range` the client sends; nothing derives it from `date_of_birth`. The Settings form treats the two as independent fields. (The public profile already derives its own `age_bracket` from the date of birth at read time, so only the user record is affected.)

## Acceptance criteria

- [x] Sign-up with a date of birth stores the matching age range
- [x] Changing the date of birth in Settings updates the age range in the form immediately and in the stored record on save
- [x] With a date of birth set, the age range can't contradict it (derived on read, so it moves with birthdays; the select is read-only with a hint); without one, it stays a free choice
- [x] Existing users with a date of birth get their age range back-filled
