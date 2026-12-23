# B-103 · Offline, opening a page not loaded yet reloads the app into a blank offline page

| Field | Value |
|-------|-------|
| **ID** | B-103 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · `util/staleBuild.js` (BI-002) |
| **Found in** | testplans 20 PWA-002 (full spec run) |
| **Related tasks** | BI-002, BR-05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by PWA-002 in the full spec run after BI-002; regression from the stale-build reload.
- Fixed: no reload while `navigator.onLine` is false; unit test in `errorBoundary.test.js`; PWA-002 passes twice in a row.

## Description

The stale-build handler reloads the tab when a lazy chunk fails to load. Offline, a chunk fails for a different reason: the reload replaces the app with the browser's offline page.

## Steps to reproduce

1. Open the app and visit Values.
2. Go offline.
3. Tap Today (its chunk not loaded yet).

## Expected

The app stays; the offline banner shows and the error page appears if the chunk can't load.

## Actual

The tab reloads into a blank page (browser offline page).

## Fix

`installStaleBuildReload` returns early when `navigator.onLine === false` (no reload, no `preventDefault`).
