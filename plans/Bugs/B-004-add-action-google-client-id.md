# B-004 · Adding an action fails: "Missing required parameter client_id."

| Field | Value |
|-------|-------|
| **ID** | B-004 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S1 Critical |
| **Area** | Frontend · action editor / Google Calendar |
| **Found in** | `/app/goals/:goalId` → Add action (request id 23c8d9891194464ba194633e8fe0dd89, error group 06eb00da87dfcabd4e842732ff62eb799da019c9) |
| **Related tasks** | I-04.26, I-04.11, I-12.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally (no `REACT_APP_GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_ID`)
- [x] 2. Fix
- [x] 3. Regression test (editor opens and saves with no client id; Google option hidden)
- [x] 4. Verified in the compose `web` build, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (334ade4). Cause confirmed: `useGoogleLogin` ran on every editor mount with an empty client id. Now `WithGoogle` renders nothing without `REACT_APP_GOOGLE_CLIENT_ID` (`googleClientId()` helper); the action editor hides the calendar option without one and mounts a small `GoogleTokenRequest` (hook + one login prompt) only when the option is ticked. Sign-up hides the Google block and "or sign up with email" without a client id. Tests: `actions.test.js` [B-004] ×2, `withGoogle.test.js`. Checked in Chrome with no client id: Add action → Save closes the editor, no page errors.

## Description

Opening **Add action** on a goal page breaks the action editor; the error tracker recorded a new frontend error group.

```
Source: frontend · Type: Error · Message: Missing required parameter client_id.
Route: /app/goals/3bd157c0-0680-4343-ba61-401645d7f0b0 · Request ID: 23c8d9891194464ba194633e8fe0dd89
Group: GET /api/v1/admin/errors/06eb00da87dfcabd4e842732ff62eb799da019c9
```

## Steps to reproduce

1. Build or run the frontend without a Google client id (the compose default: `GOOGLE_CLIENT_ID` empty).
2. Open a goal, click **Add action** for any level.

## Expected

The editor opens and the action saves. Without a client id the "Add to my Google Calendar" option is hidden.

## Actual

Google Identity Services throws "Missing required parameter client_id." and adding the action fails.

## Analysis

`canvas/ActionEditor.js` calls `useGoogleLogin(...)` unconditionally when the editor mounts, inside `WithGoogle` (`components/common/WithGoogle.js`, I-04.26) with `clientId={import.meta.env.REACT_APP_GOOGLE_CLIENT_ID}` — empty locally. GSI's `initTokenClient` throws on the empty `client_id`, in an effect, which takes the editor down. Fix: only render the Google Calendar part (and its provider/hook, as a child component) when a client id is configured **and** the user ticks the option; hide the option otherwise. Same guard for the sign-in buttons in Login / Signup (render nothing without a client id).

## Acceptance criteria

- [x] With no client id: actions can be created and edited; no Google option; no error reported
- [x] With a client id: the calendar option still works
- [x] Login / Sign-up don't error without a client id
