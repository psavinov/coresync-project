# B-095 · Light theme: the top bar is a solid white band over the hero photo

| Field | Value |
|-------|-------|
| **ID** | B-095 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / landing |
| **Found in** | owner report; landing page, light theme |
| **Related tasks** | DS-14, DS-17, DS-25 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day.

## Description

On the landing page the top bar is transparent over the hero photo in the dark theme, but in the light theme it is a
solid white band that covers the top of the photo.

## Steps to reproduce

1. Open `/` in the light theme.

## Expected

The photo shows behind the top bar in both themes, and the bar's text stays readable.

## Actual

A solid surface-coloured band with a hairline over the top 90 px of the photo.

## Analysis

`Header.js` made the header transparent only when `resolved === 'dark'` (DS-25): Daylight photos are pale and the
transparent style switches the text to white, which would be unreadable there.

## Fix

Over the hero the header is see-through in both themes. Dark: unchanged (transparent, white text). Light: new
`.header-over-light`, the theme's dark text over a fade of the page colour (88 % → 70 % → 0), so text stays readable on the
photos' darker patches; `background-origin: border-box` so the transparent bottom border doesn't repeat the fade's
opaque top as a light line. Past the photo the bar is solid as before. Checked on L1–L5 and D1. Test plan PUB-032 +
spec (fails without the fix).

## Acceptance criteria

- [x] PUB-032 passes; no line at the header's edge; Night unchanged.
