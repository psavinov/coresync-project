# B-086 · Login dialog reopens when the landing page is reloaded after /?login=1

| Field | Value |
|-------|-------|
| **ID** | B-086 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · routing / login dialog |
| **Found in** | DS-01 audit scripting |
| **Related tasks** | DI-004, B-015 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed, commit af85792. Regression: routing.test ('DI-004 …', fails on the old code) and the reload check in e2e/tests/mobile-overlays.spec.js.

## Description

`/?login=1` (email links) and the guard for /app and /settings send anonymous visitors to `/` with history state `{login: true}`, which opens the login dialog. The state stayed on the history entry, so after closing the dialog a reload (or Back to it) opened the dialog again.

## Steps to reproduce

1. Open `/?login=1` logged out; the login dialog opens.
2. Close it, reload the page.

## Expected

No dialog after the reload.

## Actual

The login dialog opens again.

## Analysis

The request was never consumed. Header now calls `onLoginRequestHandled` when it opens the dialog for a request; App replaces the current entry with the same URL and the state minus `login`.

## Acceptance criteria

- [x] Reloading `/` after closing the login dialog opened via `/?login=1` shows no dialog
