# B-047 · No Community link after login; the Community page sits under the header and the values sidebar

| Field | Value |
|-------|-------|
| **ID** | B-047 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · routing and app shell (`App.js`, `routes/CanvasRoute.js`), e2e login helper |
| **Found in** | Login from the landing page; `/app/community` (with the `social` flag on) |
| **Related tasks** | I-04.02, I-06.20 |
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

1. After logging in, the user stayed on the landing page. Its header has only Home · About · Pricing · Contact, so
   Community (and Today · Values · Report) appeared only after going into the app ("Keep improving", the values).
2. `/app/community` rendered a bare `.container` under the shell: the fixed header covered its top (the sub-nav and
   "People like you"), and the fixed values sidebar covered its left part, cutting text off.
3. The sidebar on Community said "No values yet": only the canvas loads values and goals, and Community doesn't mount it.

## Steps to reproduce

1. With `social` on, log in as Premium on `/`: no Community link in the header.
2. Open Today › Community at 1280 px: Discover / Invites / Contacts sit under the header, the cards start under the sidebar.

## Expected

Community reachable right after login; the page laid out like the other app pages, clear of the header, sidebar
and mobile tab bar, with the sidebar listing the values.

## Fix

- `App.js`: a sign-in made during this visit on `/` opens `/app` (Today), where the app nav lives. A session
  restored on page load stays on whatever URL was opened.
- `CanvasRoute.js`: Community is wrapped in the canvas's own frame (`canvas` / `canvas-container`: top 90 px,
  left `--cs-shell-left`, bottom `--cs-shell-bottom`, own scroll), text left-aligned; no new CSS (the CSS budget has
  4 bytes left). It loads values and goals for the sidebar.
- e2e `logIn` expects `/app` after login; the a11y spec goes back to `/` to scan the signed-in landing page.

## Tests

- `src/__tests__/routes/routing.test.js`: login from the landing opens `/app` with a Community link; a restored
  session stays on `/`; Community is in the canvas frame and the sidebar lists the values (both fail without the fix).
- Full suites green: frontend 1306 tests, lint, typecheck; e2e 19/19. Checked on the local stack at 1280 and 390 px.
