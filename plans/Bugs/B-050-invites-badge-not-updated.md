# B-050 · The Invites count stays after accepting or declining an invite

| Field | Value |
|-------|-------|
| **ID** | B-050 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · CORS allow-list (`app_factory.py`), seen in the Community badge |
| **Found in** | Community › Invites › Received › Accept / Decline |
| **Related tasks** | I-06.17, I-06.21, I-06.22 |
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

With a received invite, the Invites tab in Community shows the count in a red pill. Accepting (or declining) the
invite removes it from the list, but the pill keeps the old number until a page reload.

## Steps to reproduce

1. Receive an invite; open Community › Invites: the tab shows "Invites ①".
2. Accept (or decline) it: the card goes, the count stays.

## Expected

The count drops at once; the pill disappears at zero.

## Root cause

The badge store does call `refreshSocialBadge()` after an answer, and the poll sends `If-None-Match` with the last
ETag. The SPA and the API are on different origins locally (and in any split deployment), and `If-None-Match` was not
in the CORS `allow_headers`, so the browser's preflight refused every conditional poll after the first one. The
failure is swallowed by design ("keep the last count"), so the count froze at its first value. The same applied to the
other conditional polls (`/social/conversations`, chat messages).

## Fix

- `app_factory.py`: `If-None-Match` added to the CORS `allow_headers` (next to `If-Match`).

## Tests

- `test_social_chat.py::test_cors_preflight_allows_if_none_match_for_conditional_polls` (fails without the fix).
- `communityContactsChat.test.js`: answering invites updates the Invites count (2 → 1 → no pill).
- Full backend suite green (2295 passed, API contract check). Checked in a real browser on the E2E stack (seeded
  two invites): before the fix no `/social/badge` request left after accept/decline; after it the pill went 2 → 1 →
  gone.
