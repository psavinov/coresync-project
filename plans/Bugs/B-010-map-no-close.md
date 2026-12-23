# B-010 · Map view: no clear way to close it

| Field | Value |
|-------|-------|
| **ID** | B-010 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · map view |
| **Found in** | `/app/map` (`canvas/MapView.js`), opened with "Map" on the values page |
| **Related tasks** | I-04.25 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (5144316). `MapView`: "‹ Back to values" link above the title; "× Close map" button at the end of the toolbar (tooltip "Close the map (Esc)"); a document Escape listener closes the map unless a dialog (`aria-modal`) is open. Close/Escape use browser back when the map was reached inside the app (`history.state.idx > 0`), else go to /app/values. Strings in en/ru/es (`map.back`, `map.close`, `map.close_hint`). Checked in Chrome: Values → Map → Close map / Escape → /app/values; opened by direct link → Close map → /app/values. Tests: `mapView.test.js` [B-010] ×3. Noticed, not fixed: on a dark value colour (e.g. navy) the value node's label is barely readable.

## Description

After opening the map (values page → "Map"), it isn't clear how to get out of it. The page fills the content area like a full-screen view, but has no Close, Back or "Done" control; the only ways out are the browser's Back button or the header / sidebar navigation, which people don't read as "close the map".

## Steps to reproduce

1. Open Values, click "Map" (desktop width).
2. Try to close the map.

## Expected

An obvious way back to where the map was opened from, in the same place other sub-pages put it.

## Actual

Title, zoom buttons and the map; nothing that closes it.

## Analysis

`MapView` renders a heading and zoom controls only. Other sub-pages (goal page "‹ Back to {{value}}", report "Back to the report") have a back link above the title; the map has none.

## Acceptance criteria

- [x] A "‹ Back to values" link above the map title (same pattern as the goal page)
- [x] A Close (×) button at the right of the map toolbar, with an accessible name ("Close map")
- [x] Escape closes the map
- [x] Close / Escape return to the page the map was opened from (browser back) when that was an app page, otherwise to /app/values
