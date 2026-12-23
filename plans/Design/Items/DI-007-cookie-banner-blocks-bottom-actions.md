# DI-007 · Cookie banner covers bottom actions on mobile (onboarding Next can't be tapped)

| Field | Value |
|-------|-------|
| **ID** | DI-007 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Bug |
| **Found in** | DS-19 |
| **Related tasks** | DS-13, DS-15, I-13 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed in commit f1fdb2c (bug record B-085). While the non-modal cookie notice is up, CookieConsent publishes its height (+ gaps) as --cs-cookie-space (ResizeObserver); body and the app's scroll container pad their bottom by it and the floating + sits above it. Not done: the 'more compact notice' idea (not needed once nothing is covered; text belongs to the legal copy). E2E at 375 (mobile-overlays.spec): onboarding Next is tappable with the notice up; it fails without the fix. Landing full-page baselines grow by the reserved space (18 updated).

## Gap

At 375 px the fixed cookie banner (~190 px) overlays the bottom of the page and the page has no matching bottom space, so the onboarding Next button stays under it even when scrolled; Playwright reports the banner intercepting the tap (`audit/ux-walk/375-*/08-onb-values-blocked.png`). Same on the landing page (Get started area) and app pages with a bottom bar.

## Proposal

While the banner is shown, reserve its height at the bottom of the page (CSS variable set by the banner, `padding-bottom` on the page) and keep the banner above the tab bar; make the banner more compact on mobile (one sentence + buttons, details behind 'Choose'). Layout test at 375: every page's last primary is tappable with the banner up.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] With the cookie banner visible, onboarding Next and every page's bottom content can be tapped at 375 px
