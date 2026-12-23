# B-002 · Landing page: scrolling to About doesn't work (click or manual)

| Field | Value |
|-------|-------|
| **ID** | B-002 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · landing / header navigation |
| **Found in** | `/` (landing page) |
| **Related tasks** | I-04.02, I-04.20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally (click "About" in the header; scroll with wheel/touch)
- [x] 2. Fix
- [x] 3. Regression test (click scrolls to the section top; manual scroll is never taken over)
- [x] 4. Verified by eye (desktop + mobile), docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (2912647). The header no longer scrolls on every active-section change; it scrolls only on an explicit click (and once for an initial `#hash`), with `block: 'start'` and `scroll-margin-top: 70px` on the sections; scroll position only moves the highlight. `ScrollContext.scrollToElement` retries a few frames when coming from /app before the landing page renders. Removed the hero's `background-attachment: fixed`. Tests: `landingScroll.test.js`, `CanvasScroll.test.js`. Checked in Chrome: About lands at 70 px (below the header), a 900 px wheel scroll stays at 900.

## Description

On the landing page, clicking **About** in the header doesn't bring the About section into view properly, and scrolling the page by hand is jumpy or snaps back.

## Steps to reproduce

1. Open `/` signed out.
2. Click **About** in the header — or scroll down with the mouse wheel / finger.

## Expected

Click: the About section's top aligns under the fixed header. Manual scroll: the page scrolls freely; the header only highlights the current section.

## Actual

The click lands in the wrong place (or nowhere); manual scrolling is fought by the page.

## Analysis

Two-way loop between scroll position and the active section: `util/ScrollHandler.js` sets `scrollRef` from the scroll position → `components/Header.js` turns that into `activeSection` → an effect calls `scrollToElement(activeSection)` (`context/ScrollContext.js`), which runs `scrollIntoView({ block: 'end' })` **again** while the user scrolls. `block: 'end'` also aligns the section's bottom, so a tall About section shows its end, not its start. The hero's `background-attachment: fixed` (landing.module.css) adds scroll jank on some browsers. Fix: scroll only on explicit navigation (click / hash), align to the start with an offset for the fixed header (`scroll-margin-top`), and let scroll position only update the highlight.

## Acceptance criteria

- [x] Clicking About / Contact / Home scrolls to the top of that section, below the header
- [x] Wheel, trackpad and touch scrolling are never interrupted
- [x] The header highlights the section in view; reduced motion still jumps instantly
