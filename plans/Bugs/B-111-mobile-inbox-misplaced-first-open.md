# B-111 · Mobile: the notifications panel opens partly off-screen on the first tap after a reload

| Field | Value |
|-------|-------|
| **ID** | B-111 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / bell inbox (`InboxPopover.js`, `Header.js`, `Header.module.css`) |
| **Found in** | any page, viewport < 992 px (reported at 320 and 460 px), first tap on the bell after a reload |
| **Related tasks** | I-08.15, B-110 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done. Not reproduced in headless Chromium after B-110's Popper update; the placement no longer depends on Popper's measure on mobile, so it can't recur.

## Description

On a phone, the first tap on the bell after a page reload shows the notifications panel misplaced, about a quarter of it off-screen; the second tap shows it correctly.

## Expected

On mobile the panel appears at once with its final size and position.

## Actual

First open placed from a measure that doesn't match the final panel; correct only from the second open.

## Analysis

- Popper placed the popover from a measure taken on mount, while it showed "Loading…" (narrower) and before the list arrived; the loaded panel then didn't fit (B-110 added a re-place on content change, which hid it in headless tests but left a visible jump and depended on timing, fonts and device).
- `InboxPopover` spread Overlay's props after its own `className`, so Overlay's `className` replaced `popover-notifications`: the panel's own width rule (20rem) never applied, and Bootstrap's 276 px cap did. That's also why the Russian footer wrapped.

Fix:
- Below `lg` (991.98 px) a Popper modifier (`INBOX_POPPER_CONFIG`, phase beforeWrite) replaces the computed styles: `position: fixed`, 8 px under the bell, 8 px from both edges, `max-height` to the bottom of the viewport; no arrow. Same size and place on every open, from the first frame; the list scrolls inside (`.popover-body`), header and footer stay.
- Desktop: the class is merged, so the fixed 22rem width applies (no widening when the list replaces "Loading…"; Clear read / Clear all fit in es and ru).

Verified on a production build (`vite build` + preview) with a mocked API, inbox answering at once and after 400 ms: 320 px → 8–312, 460 px → 8–452 on the loading frame, loaded, and second open; 1280 px → 923–1275 throughout. Same at 390 px in en, es, ru with the footer on one line.

## Acceptance criteria

- [x] Mobile: first open has the final size and place.
- [x] `layout.test.js` "[B-111] the inbox keeps its own class…" and "[B-111] below lg the inbox is a sheet…".
