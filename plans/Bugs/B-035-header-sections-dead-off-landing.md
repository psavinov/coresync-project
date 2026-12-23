# B-035 · Help Center (and other non-landing pages): header About / Contact do nothing

| Field | Value |
|-------|-------|
| **ID** | B-035 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · header navigation (`components/Header.js`, `App.js`, `context/ScrollContext.js`) |
| **Found in** | `/help`, `/help/:slug`, `/accessibility`, `/whats-new`, 404 |
| **Related tasks** | I-04.02, I-14.14, B-002 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Cause: Home / About / Contact only scroll to a landing section (`scrollToRef` → `scrollToElement`). Leaving a page was handled only for the app (`setOpenCanvas(false)` navigates `/app…` → `/`); on Help, Accessibility, What's new and 404 there is no such section and nothing navigates, so the click does nothing.
- Fix: `App` passes `goToLanding` (navigate `/`) to `Header`; `scrollToRef` calls it when the route isn't the landing, then scrolls as before. `scrollToElement` now waits up to ~2 s of frames (was ~0.5 s) for the section, since the landing chunk may still be downloading on a first visit.
- Verified in Chromium (`vite preview`): from `/help`, About and Contact land on `/` with the section right under the fixed header.
- Regression: `src/__tests__/components/landingScroll.test.js`: from `/help`, `/accessibility` and a 404, About / Contact go to `/` and scroll to the section (fails without the fix).

## Description

On the Help Center, the header shows Home · About · Contact, but clicking About or Contact keeps the Help Center open.

## Steps to reproduce

1. Open the Help Center (`/help`).
2. Click About (or Contact) in the header.

## Expected

The landing page opens at the About (or Contact) section.

## Actual

Nothing happens; the Help Center stays open.

## Acceptance criteria

- [x] About / Contact / Home from any non-landing, non-app page open the landing page at that section.
- [x] Landing page and app behaviour unchanged (B-002 tests pass).
- [x] Unit regression test.
