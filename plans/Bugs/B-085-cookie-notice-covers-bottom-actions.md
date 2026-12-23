# B-085 · Cookie notice covers bottom actions on phones (onboarding Next can't be tapped)

| Field | Value |
|-------|-------|
| **ID** | B-085 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · cookie notice / page layout |
| **Found in** | DS-19 UX walk, 375 px |
| **Related tasks** | DI-007, SF-039, B-038 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Fixed, commit f1fdb2c. Regression: e2e/tests/mobile-overlays.spec.js (trial tap on onboarding Next with the notice up) fails on the old code ('section … intercepts pointer events').

## Description

The first-visit cookie notice is a fixed, non-modal card at the bottom (~190 px at 375 px). Pages didn't reserve room for it, so the last controls (onboarding Next, landing bottom content, the floating +) stayed underneath even when scrolled to the end.

## Steps to reproduce

1. Fresh browser at 375 px, don't answer the cookie notice.
2. Sign up / log in as a new user and start onboarding; pick values.
3. Scroll down and tap Next.

## Expected

Next can be scrolled clear of the notice and tapped.

## Actual

The notice intercepts the tap.

## Analysis

While the non-modal notice is shown, `CookieConsent` sets `--cs-cookie-space` (its height + gaps, kept current with a ResizeObserver) on <html> and removes it afterwards. `body` (public pages) and `.canvas-container` (app pages) pad their bottom by it; the FAB's offset includes it. The modal 'Cookie settings' dialog is unchanged.

## Acceptance criteria

- [x] With the cookie notice visible, onboarding Next and every page's bottom content can be tapped at 375 px
