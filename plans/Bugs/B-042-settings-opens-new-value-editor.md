# B-042 · Opening Settings from the values screen also opens the "New value" editor

| Field | Value |
|-------|-------|
| **ID** | B-042 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · app shell (`routes/CanvasRoute.js`, `canvas/MyCoreSync.js`) |
| **Found in** | /app/values › profile menu › Settings |
| **Related tasks** | I-04.01, I-04.02, I-04.11 |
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

On the values screen, clicking Settings opens the Settings dialog and, at the same time, the "New value" side editor
on the right. The value editor should only open when the user asks to add a value.

## Steps to reproduce

1. /app/values, click "Add value" (or the "+"), close the editor without saving.
2. Profile menu › Settings.

## Expected

Only the Settings dialog.

## Actual

Settings on top and the "New value" editor on the right.

## Analysis

`CanvasShell` keeps the last "+" tap in `addRequest` state; `MyCoreSync` opens the editor from an effect whenever it
mounts with a request. Settings navigates to `/settings`, which `CanvasShell` rewrites to `/settings/profile` by
returning `<Navigate>`; that unmounts `MyCoreSync`, and the fresh one replays the stale request and opens the value
editor again. Fix: the request is consumed — `MyCoreSync` calls `onAddHandled` after acting on it and `CanvasShell`
clears it — so a remount can never replay an old tap (each new tap is still a fresh object).

## Acceptance criteria

- [x] After using and closing "Add value", Settings opens only Settings. Test: `__tests__/routes/routing.test.js` (B-042).
