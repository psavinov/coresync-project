# B-044 · Social & privacy says "Add: a short bio", but there is no field to write one

| Field | Value |
|-------|-------|
| **ID** | B-044 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · Settings › Social & privacy (`components/profile/SocialPrivacySettings.js`); Backend · profile (`controller/profile_controller.py`) |
| **Found in** | Settings › Social & privacy, card completeness hint |
| **Related tasks** | I-05.17, I-06.10 |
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

The completeness hint says "Your card is 80% complete. Add: a short bio", but the tab has no bio field, so the card can
never reach 100 % and the hint is a dead end. There is a "Bio" visibility switch for a bio that can't be written.

## Steps to reproduce

1. Settings › Social & privacy with intents, languages, life stage and city set.

## Expected

A field to write the bio; the hint leads to it.

## Actual

No bio input anywhere in the app.

## Analysis

The API already stores `bio` (`Profile.bio`, ≤ 160 characters, `PATCH /users/:id/profile`), serializes it on the card
when `social.show.bio` is on, and counts it for completeness — only the input was never built. Also, a bio is shown to
strangers but wasn't run through the content filter that invites get.

Fix:
- **FE**: "Short bio" textarea at the top of the tab (160 max, live `n/160` counter, placeholder example, help text
  saying it shows on the card when "Bio" is on and must have no contact details). Saved on blur (not per keystroke)
  through the tab's usual autosave; the preview card refreshes. A rejected bio shows a field error.
- **FE**: every item of "Add: …" in the completeness hint is now a link that scrolls to and focuses its field.
- **BE**: `bio` is trimmed, blank clears it (`null`), and it goes through `check_text(kind="invite")` — slurs,
  profanity and contact details (email, phone, links, handles) are rejected with 400 `VALIDATION_ERROR`
  (`fields[0] = {field: "bio", rule: "content", params.reasons}`).

## Acceptance criteria

- [x] Bio can be written, saved, cleared; counter and 160 limit. Test: `__tests__/components/socialPrivacySettings.test.js`.
- [x] "a short bio" in the hint focuses the field.
- [x] Contact details / slurs in a bio are rejected with a field error. Test: `backend/test/test_profile_api.py`.
