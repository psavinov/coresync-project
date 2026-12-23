# DS-13 · Alerts, banners, toasts, badges, empty states, skeletons

| Field | Value |
|-------|-------|
| **ID** | DS-13 |
| **Type** | Design task |
| **Status** | ✅ Done |
| **Phase** | P2 · Components |
| **Estimate** | 0.75 d |
| **Depends on** | DS-08, DS-09 |
| **Related tasks** | I-04.04, I-04.16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Scope confirmed against the code, `Design-System.md` / `UX-Hints.md` and the DS-01 screenshots
- [x] 2. Implemented
- [x] 3. Tests added (unit, contrast check, visual snapshots light + dark, axe as relevant)
- [x] 4. Verified in the running app on the full matrix (light + dark × 375 / 768 / 1280 px, see `Design-System.md` §10); budgets green
- [x] 5. Docs updated (`docs/design-system.md`, gallery), task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done, commit ee13b43. Decisions: (1) <Notice> is our own markup on Bootstrap's .alert classes (not react-bootstrap Alert), so banners, inline notices and the remaining react-bootstrap <Alert> form errors share one tinted style; text stays body colour, and status colour is used only on the icon and links; (2) roles: danger → alert, everything else → status (the email-confirmation banner moved from alert to status since it persists on every page; the signup E2E was updated); staff MFA keeps role=alert; (3) empty states: illustration + sentence + one action. Exceptions: Goal tree (the toolbar's Add goal is the action), Discover (matches arrive daily, nothing to do), report history (time-based), sidebar and inbox (compact, no art), admin KPIs (staff table); Contacts and Invites point to Discover; report Values points to Values; (4) toasts lost the Bootstrap side stripe (status in the icon, radius lg); skeletons already used the card shapes (radius lg / sm), unchanged; (5) hint budget hook (DS-20) not landed yet, so banners aren't wired to it (DS-20 should do that).

## Objective

Soft-tinted alerts and page banners with icons, restyled toasts, empty states built from illustration + sentence + one button, skeletons matching the new shapes.

## Themes and viewports

_Every task covers Daylight + Night and mobile + desktop (matrix in `Design-System.md` §10). Task-specific checks:_

- **Light + dark:** Tinted alert/banner backgrounds defined per theme (not transparent overlays that turn muddy on dark).
- **Mobile + desktop:** Toasts bottom-centre above the bottom tab bar and safe area on mobile, bottom-left on desktop; banners wrap without pushing the primary action off screen at 375 px.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Alert variants info/success/warning/danger; inline vs page banner; dismissible banners share one component — _info / success / warning / danger / neutral; inline vs `banner` (outer margin, no print); dismiss via `onDismiss` (labelled close button); one component for all dismissible notices_
- [x] Banners (email, offline, staff MFA, install) use the shared banner and the hint budget hook from DS-20 when it lands — _Email, offline, staff MFA, install, email verification (3), micro-survey, Today's review prompt and insight all use <Notice>; DS-20 hint budget: N/A until DS-20 lands (noted there)_
- [x] Empty-state component used on every empty list (inventory from DS-01) — _`EmptyState` used on Values, Goal tree, Map, Discover, Contacts, Invites, report Values, report history, sidebar, inbox; guard test: no bare `<p>{t('…empty')}</p>` left (admin KPIs excepted)_

## Outputs

- `Banner`, `EmptyState` components; restyled toasts

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Feedback components on the design system. `<Notice>`: soft-tinted surface, status icon, message, optional actions and a labelled dismiss; `banner` for full-width strips. All banners (email, verification, offline, staff MFA, install, survey) and Today's prompts use it, and react-bootstrap <Alert> gets the same tint, so no raw Bootstrap alert look is left (guarded). `<EmptyState>`: decorative illustration, one sentence, at most one action; it replaces every bare empty paragraph (guarded), with exceptions listed. Toasts drop the side stripe. Gallery shows all of it in both themes. Before/after: `audit/ds13/`.

## Acceptance criteria

- [x] No raw react-bootstrap `Alert` styling left — _token tint on every .alert; hand-made alert markup guarded_
- [x] Every empty list has an empty state with one action — _exceptions listed in the resume note_
