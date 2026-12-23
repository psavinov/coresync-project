# B-110 · Notifications: no way to clear read notifications

| Field | Value |
|-------|-------|
| **ID** | B-110 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · notifications inbox API; Frontend · header / bell inbox (`InboxPopover.js`, `Header.js`) |
| **Found in** | bell inbox, web and mobile |
| **Related tasks** | I-08.04, I-08.15, B-014 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done. Needs the api/events images rebuilt with the web one (new routes and control event).

## Description

Read notifications pile up in the bell inbox; there is only "Mark all read", nothing removes them.

## Expected

A way to clear read notifications (all at once and one by one), on web and mobile.

## Actual

No clear or dismiss anywhere; read items stay until the 90-day TTL.

## Analysis / design

API (I-08.04 had only read / read-all):
- `POST /users/<id>/inbox/<nid>/clear` dismisses one (also marks it read) → `{batch, unread}`.
- `POST /users/<id>/inbox/clear-read` clears every read one → `{cleared, batch, unread}`.
- `POST /users/<id>/inbox/clear-all` (follow-up, same day) clears all; unread ones are marked read first (seen: no digest e-mails them later) → same shape.
- `POST /users/<id>/inbox/restore {batch}` undoes a clear → `{restored, unread}`.
- All three publish the new control event `notification.cleared` (other tabs/devices reload the list; `unread` updates the badge).
- Soft clear: `cleared_at` / `cleared_batch` on the document, never listed; it stays until the 90-day TTL so its dedupe key still blocks a producer from re-creating a cleared notification (a hard delete would let a retried reminder job bring it back).

UI (same popover on desktop and phone):
- Each row gets a dismiss × (44 × 44). With a mouse it appears on hover or keyboard focus; on touch screens it is always visible (no hover there). Accessible name "Dismiss: <notification text>".
- Footer "Clear read" (only while the list has both read and unread items) and "Clear all" (whenever it isn't empty); Mark all read stays in the header.
- No confirm dialog: both actions leave "N notifications cleared. / Notification dismissed." with **Undo** in the footer (role=status, focus moves to Undo) until the popover closes — no timer to beat.
- The clicked buttons replace themselves, so their clicks stop propagation; otherwise the popover's rootClose read them as outside clicks and closed it.
- Popper re-places the popover when its content changes: on a phone the first open was placed while "Loading…" and the loaded list overflowed the right edge.

Verified in Chromium with a mocked API at 1280 px (mouse) and 390 px (touch): × hidden until hover on desktop, always shown on touch; dismiss, undo and clear read keep the popover open, focus lands on Undo; popover inside the viewport on first open (122–385 of 390).

## Acceptance criteria

- [x] Clear read and per-row dismiss, both undoable, on web and mobile.
- [x] Backend: `test_inbox_api.py` "test_clear_read_dismiss_and_undo", "test_clear_is_per_user".
- [x] Frontend: `layout.test.js` "[B-110] …" (5 tests, incl. axe and Clear all).
- [x] Backend: "test_clear_all_includes_unread_and_undo_brings_them_back_read".
- [x] OpenAPI snapshot, `schema.d.ts`, metrics catalog regenerated.
