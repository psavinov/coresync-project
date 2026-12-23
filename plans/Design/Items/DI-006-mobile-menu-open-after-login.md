# DI-006 · Mobile menu stays open over the app after logging in from it

| Field | Value |
|-------|-------|
| **ID** | DI-006 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Bug |
| **Found in** | DS-19 |
| **Related tasks** | DS-14, B-047 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed in commit 38dd6fa (bug record B-084). Header closes the menu when Log in / Sign up is picked from it, and on any change of the signed-in user or app/landing mode. Unit tests (layout.test) and E2E at 375 (mobile-overlays.spec) fail without the fix, pass with it.

## Gap

At < 992 px, Log in sits in the header menu. After a successful login the app navigates to /app (or /app/welcome) but the menu panel stays open, covering the page (DS-19 walk, `audit/ux-walk/375-*/04-mobile-after-login.png`).

## Proposal

Close the menu on route change and on login (Header: reset the open state when `location.pathname` or `profile` changes); unit test + E2E at 375. File as B-NNN in `plans/Bugs/` when picked up.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] After logging in from the mobile menu the menu is closed and the page is usable
